from hashlib import sha256
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from sklearn.metrics import auc
from streamlit.testing.v1 import AppTest

from tb_app.datos import ErrorEvidencia, ErrorModelo, RepositorioEvidencias, leer_modelo_v1
from tb_app.inferencia import OPCIONES, ErrorEntrada, cargar_modelos, construir_entrada, simular
from tb_app import r2d2
from tb_app.r2d2 import EVIDENCIA
from tb_app.servicios import EXTERNA, INTERNA, METRICAS, celdas_matriz, evaluaciones


APP = Path(__file__).resolve().parents[1] / "app.py"


def abrir_app():
    return AppTest.from_file(str(APP), default_timeout=15).run()


class FuentesTest(TestCase):
    def test_archivo_ausente_y_json_invalido(self):
        with TemporaryDirectory() as temporal:
            repo = RepositorioEvidencias(temporal)
            archivo = Path(temporal) / "resultados.json"
            with self.assertRaisesRegex(ErrorEvidencia, "Falta la evidencia"):
                repo.leer_json(archivo.name)
            archivo.write_text("{", encoding="utf-8")
            with self.assertRaisesRegex(ErrorEvidencia, "No se pudo leer"):
                repo.leer_json(archivo.name)

    def test_formato_incompatible(self):
        with TemporaryDirectory() as temporal:
            for relativo in (INTERNA, EXTERNA):
                destino = Path(temporal) / relativo
                destino.parent.mkdir(parents=True)
                destino.write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ErrorEvidencia, "esquema incompatible"):
                evaluaciones(RepositorioEvidencias(temporal))


class InterfazTest(TestCase):
    def test_inicio_y_datos_muestran_la_cohorte_r2d2(self):
        app = abrir_app()
        self.assertFalse(app.exception)
        self.assertIn("Tamizaje de tuberculosis pulmonar", app.markdown[1].value)
        evidencia = RepositorioEvidencias().leer_json(EVIDENCIA)
        registro = evidencia["resultados"]["ultra"]["cad_pcr_hr"]
        self.assertEqual([m.value.replace("\u202f", "") for m in app.metric],
                         [str(registro["total"]["n"]), "5", "0,939", "89,4 %"])
        app.radio(key="seccion").set_value("Datos").run()
        self.assertFalse(app.exception)
        self.assertEqual(app.title[0].value, "Datos de R2D2 TB")
        self.assertEqual(sum(app.dataframe[0].value["Evaluados"]), registro["total"]["n"])
        self.assertEqual(sum(app.dataframe[0].value["Indeterminados"]), 4)

    def test_evaluacion_actualiza_modelo_pais_y_referencia(self):
        app = abrir_app()
        app.radio(key="seccion").set_value("Modelos y evaluación").run()
        evidencia = RepositorioEvidencias().leer_json(EVIDENCIA)
        for objetivo, pais, variante in (("ultra", "Philippines", "cad_pcr_hr"),
                                        ("microbiologica", "Vietnam", "cad_pcr")):
            app.selectbox(key="r2_referencia").set_value(objetivo)
            app.selectbox(key="r2_alcance").set_value(pais)
            app.selectbox(key="r2_variante").set_value(variante).run()
            self.assertFalse(app.exception)
            self.assertFalse(app.warning)
            self.assertEqual(len(app.get("vega_lite_chart")), 4)
            matriz = evidencia["resultados"][objetivo][variante]["por_pais"][pais]["matriz"]
            self.assertTrue(any(f"{matriz['FN']} falsos negativos" in m.value for m in app.markdown))
            self.assertTrue(any(f"{matriz['FP']} falsos positivos" in m.value for m in app.markdown))

    def test_simulacion_desde_el_formulario_y_navegacion(self):
        app = abrir_app()
        app.radio(key="seccion").set_value("Simulación académica").run()
        self.assertFalse(app.exception)
        app.selectbox(key="sim_pais").set_value("Uganda")
        app.number_input(key="sim_cad").set_value(40.0)
        app.button[0].click().run()
        self.assertFalse(app.error)
        self.assertEqual(sum("Clase Xpert Ultra" in m.value for m in app.markdown), 2)
        app.radio(key="seccion").set_value("Inicio").run()
        self.assertEqual(app.radio(key="seccion").value, "Inicio")

    def test_modelo_ausente_muestra_error_controlado(self):
        app = abrir_app()
        app.radio(key="seccion").set_value("Simulación académica").run()
        with patch("tb_app.r2d2_presentacion.cargar_simuladores", side_effect=ErrorModelo("Falta el modelo.")):
            app.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertIn("Falta el modelo", app.error[0].value)

    def test_evidencia_ausente_muestra_error_controlado(self):
        with TemporaryDirectory() as temporal:
            with patch("tb_app.datos.RepositorioEvidencias", return_value=RepositorioEvidencias(temporal)):
                app = abrir_app()
        self.assertFalse(app.exception)
        self.assertIn("Falta la evidencia", app.error[0].value)



class ResultadosTest(TestCase):
    def test_curvas_y_umbrales_r2d2_coinciden_con_las_metricas_publicadas(self):
        repo = RepositorioEvidencias()
        resultados = r2d2.cargar_evidencia(repo)["resultados"]
        manifiesto = r2d2.cargar_manifiesto(repo)
        modelos = r2d2.cargar_simuladores(manifiesto)
        for objetivo, variantes in resultados.items():
            for variante, registro in variantes.items():
                for alcance, curvas in manifiesto["curvas"][objetivo][variante].items():
                    fila = registro["total"] if alcance == "total" else registro["por_pais"][alcance]
                    with self.subTest(objetivo=objetivo, variante=variante, alcance=alcance):
                        self.assertAlmostEqual(float(auc(*curvas["roc"])), fila["roc_auc"], places=12)
                        self.assertAlmostEqual(float(auc(*curvas["pr"])), fila["pr_auc"], places=12)
                        if objetivo == "ultra" and alcance in modelos and variante in r2d2.ENTRADAS:
                            self.assertEqual(modelos[alcance][variante][1], fila["umbral"])

    def test_rechaza_entradas_r2d2_invalidas_antes_de_consultar_el_modelo(self):
        manifiesto = r2d2.cargar_manifiesto(RepositorioEvidencias())
        ejemplo = {"cad": 58.0, "pcr": 12.0, "host_response": -1.50}
        for dato in ({}, dict(ejemplo, cad=101.0), dict(ejemplo, pcr=float("nan")),
                     dict(ejemplo, host_response=False)):
            with self.subTest(dato=dato), self.assertRaises(r2d2.EntradaInvalida):
                r2d2.simular({}, manifiesto, "India", dato)

    def test_metricas_y_orientacion_de_todas_las_matrices(self):
        repo = RepositorioEvidencias()
        fuentes = {"Kharitode": (repo.leer_json(INTERNA), "prueba_interna"),
                   "STOMP-TB": (repo.leer_json(EXTERNA), "externa")}
        for codigo, resultado in evaluaciones(repo)["modelos"].items():
            for cohorte, (fuente, clave) in fuentes.items():
                esperado = fuente["modelos"][codigo][clave]
                with self.subTest(modelo=codigo, cohorte=cohorte):
                    for fila, metrica in zip(resultado["comparacion"], METRICAS, strict=True):
                        self.assertEqual(fila[cohorte], esperado[metrica])
                    self.assertEqual(
                        [(c["Xpert observado"], c["Clase asignada"], c["Código"], c["Registros"])
                         for c in celdas_matriz(resultado[cohorte])],
                        [(observado, asignada, k, esperado["confusion"][k]) for observado, asignada, k in (
                            ("Negativo", "Negativo", "VN"), ("Negativo", "Positivo", "FP"),
                            ("Positivo", "Negativo", "FN"), ("Positivo", "Positivo", "VP"),
                        )],
                    )

    def test_integridad_v1(self):
        repo = RepositorioEvidencias()
        hashes = repo.leer_json("Revision_Clinica/fuentes-e-integridad.json")["sha256_v1"]
        hashes_externos = {
            "resultados.json": "477138aa83fe298cbfb1cfa722fbfac77ffd87d4ad9c2c227a5e8d6c2dc97745",
            "tablas.md": "c5b7c648c4f4e03d721763810a0545b8bb13e71a3cafb8f38c1b3e70f8e70543",
            "figura-4-roc.png": "bc933f708e8b42946f174a306837f2bff4b80228df4b267811972a3befb56a60",
            "figura-5-pr.png": "e6ab1e191ef0c6174525d898287ef8645587ec74ac35b52a417c34f6f96dff68",
            "figura-6-matrices.png": "7e22ebb363b40e432185535e8290976b2fa80ad113d63a06bf3caece7ec3cfc4",
        }
        hashes.update({f"03_Evidencias/Validacion_Externa/{archivo}": h for archivo, h in hashes_externos.items()})
        for relativo, huella in hashes.items():
            with self.subTest(archivo=relativo):
                self.assertEqual(sha256((APP.parents[1] / relativo).read_bytes()).hexdigest(), huella)


class SimulacionTest(TestCase):
    def test_rechaza_un_esquema_de_modelo_incompatible(self):
        with patch("joblib.load", return_value=object()), self.assertRaisesRegex(ErrorModelo, "incompatibles"):
            cargar_modelos(RepositorioEvidencias())

    def test_carga_pipelines_y_ejecuta_todo_el_dominio_v1(self):
        modelos = cargar_modelos(RepositorioEvidencias())
        self.assertEqual(tuple(modelos), ("logistica", "arbol"))
        resultados = set()
        for combinacion in product(*OPCIONES.values()):
            valores = dict(zip(OPCIONES, combinacion, strict=True))
            entrada = construir_entrada(valores)
            self.assertEqual(tuple(entrada.columns), tuple(OPCIONES))
            clases = simular(modelos, valores)
            self.assertEqual(clases, {codigo: int(modelo.predict_proba(entrada)[0, 1] >= 0.50)
                                      for codigo, modelo in modelos.items()})
            resultados.add(tuple(clases.values()))
        self.assertTrue(any(a == b for a, b in resultados))
        self.assertTrue(any(a != b for a, b in resultados))

    def test_rechaza_valores_y_campos_invalidos_antes_de_inferencia(self):
        ejemplo = {"grupo_edad": "[15,25)", "sexo_femenino": 0, "diabetes_declarada": 1}
        for valores in ({}, dict(ejemplo, grupo_edad="20"), dict(ejemplo, sexo_femenino=True),
                        dict(ejemplo, diabetes_declarada=2), dict(ejemplo, otro=0)):
            with self.subTest(valores=valores), self.assertRaises(ErrorEntrada):
                simular({}, valores)

    def test_lectura_rechaza_modelo_ausente_o_con_huella_distinta(self):
        with TemporaryDirectory() as temporal:
            with self.assertRaisesRegex(ErrorModelo, "No se pudo abrir"):
                leer_modelo_v1("arbol", "0" * 64, temporal)
            (Path(temporal) / "arbol.joblib").write_bytes(b"contenido ajeno")
            with self.assertRaisesRegex(ErrorModelo, "SHA-256"):
                leer_modelo_v1("arbol", "0" * 64, temporal)

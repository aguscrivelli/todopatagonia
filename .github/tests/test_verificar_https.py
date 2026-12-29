import importlib.util
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "verificar_https", ".github/actions/publicar-hostinger-git/verificar_https.py")
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)


class VerificarTest(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.sitio = Path(d.name)
        for ruta in (v.MARCADOR, *v.RUTAS):
            (self.sitio / ruta).parent.mkdir(parents=True, exist_ok=True)
            (self.sitio / ruta).write_text(f"nuevo {ruta}", encoding="utf-8")
        self.t = 0

    def bien(self, url):
        ruta = url.split("?")[0].removeprefix("https://x/")
        if ruta == "" or ruta.endswith("/"):
            ruta += "index.html"
        return "ok", (self.sitio / ruta).read_bytes()

    def correr(self, pedir):
        def dormir(s):
            self.t += s
        return v.verificar(self.sitio, "https://x", "c", pedir=pedir, reloj=lambda: self.t, dormir=dormir)[0]

    def test_version_nueva(self):
        self.assertEqual(self.correr(self.bien), "verificado")

    def test_nunca_responde(self):
        self.assertEqual(self.correr(lambda u: ("sin_conexion", "timeout")), "sin_conexion")
        self.assertLess(self.t, 200)

    def test_version_vieja_es_error(self):
        self.assertEqual(self.correr(lambda u: ("ok", b"viejo")), "falla")

    def test_sitio_con_error(self):
        self.assertEqual(self.correr(lambda u: ("falla", "HTTP 500")), "falla")

    def test_vieja_y_despues_sin_conexion_es_error(self):
        self.assertEqual(self.correr(lambda u: ("ok", b"viejo") if self.t < 10 else ("sin_conexion", "")), "falla")

    def test_tarda_en_actualizarse(self):
        self.assertEqual(self.correr(lambda u: ("ok", b"viejo") if self.t < 200 else self.bien(u)), "verificado")


if __name__ == "__main__":
    unittest.main()

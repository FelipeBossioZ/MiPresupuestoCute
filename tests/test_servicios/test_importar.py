import io
from decimal import Decimal
from datetime import date
import pandas as pd
from app.servicios.importar_excel import (
    importar_excel,
    _procesar_fecha,
    _limpiar_columna,
    _encontrar_fila_encabezado,
)
from app.modelos import Rubro, Movimiento


class TestFuncionesAuxiliares:
    def test_procesar_fecha_datetime(self):
        from datetime import datetime
        resultado = _procesar_fecha(datetime(2026, 3, 15, 10, 30))
        assert resultado == date(2026, 3, 15)

    def test_procesar_fecha_date(self):
        resultado = _procesar_fecha(date(2026, 5, 1))
        assert resultado == date(2026, 5, 1)

    def test_procesar_fecha_string(self):
        resultado = _procesar_fecha('2026-01-15')
        assert resultado == date(2026, 1, 15)

    def test_procesar_fecha_invalida(self):
        resultado = _procesar_fecha('no es una fecha')
        assert resultado == date.today()

    def test_limpiar_columna_tildes(self):
        assert _limpiar_columna('código del Égreso') == 'CODIGO DEL EGRESO'

    def test_limpiar_columna_espacios(self):
        assert _limpiar_columna('  fecha  ') == 'FECHA'

    def test_limpiar_columna_none(self):
        assert _limpiar_columna(None) == ''

    def test_encontrar_fila_encabezado(self):
        df = pd.DataFrame([
            ['Info', 'Empresa XYZ', '', ''],
            ['Reporte', 'Mes Enero', '', ''],
            ['FECHA', 'CODIGO', 'CONCEPTO', 'DEBITOS'],
            ['2026-01-01', '1', 'Pago', 100],
        ])
        resultado = _encontrar_fila_encabezado(df)
        assert resultado == 2


class TestImportarExcel:
    def _crear_excel(self, datos: list[dict], fila_extra_arriba: bool = False) -> io.BytesIO:
        """Helper para crear archivos Excel en memoria."""
        if fila_extra_arriba:
            filas = [['', 'Reporte Financiero', '', '', '', '', '', '', '']]
            filas.append(list(datos[0].keys()))
            for d in datos:
                filas.append(list(d.values()))
            df = pd.DataFrame(filas)
        else:
            df = pd.DataFrame(datos)

        output = io.BytesIO()
        df.to_excel(output, index=False, header=not fila_extra_arriba)
        output.seek(0)
        return output

    def test_importar_basico(self, app, db_session):
        """Importa un archivo con un egreso y crea el rubro automáticamente."""
        datos = [{
            'FECHA': '2026-01-15',
            'CODIGO DEL EGRESO': 1,
            'CODIGO DEL INGRESO': '',
            'CONCEPTO DEL EGRESO': 'Servicios Publicos',
            'DEBITOS': 150000,
            'CREDITOS': 0,
            'ETIQUETA': 'OFICINA',
            'OBSERVACIONES': 'Factura EPM',
        }]
        archivo = self._crear_excel(datos)

        with app.app_context():
            resultado = importar_excel(archivo)
            assert resultado.movimientos_creados == 1
            assert resultado.rubros_creados == 1

            rubro = Rubro.query.filter_by(codigo_oficial='1').first()
            assert rubro is not None
            assert rubro.nombre == 'Servicios Publicos'

            mov = Movimiento.query.first()
            assert mov.monto == Decimal('150000')
            assert mov.tipo == 'EGRESO'
            assert mov.detalle == 'Factura EPM'

    def test_no_duplicar_movimientos(self, app, db_session):
        """Importar el mismo archivo dos veces no debe duplicar registros."""
        datos = [{
            'FECHA': '2026-01-15',
            'CODIGO DEL EGRESO': 5,
            'CODIGO DEL INGRESO': '',
            'CONCEPTO DEL EGRESO': 'Arriendo',
            'DEBITOS': 200000,
            'CREDITOS': 0,
            'ETIQUETA': '',
            'OBSERVACIONES': '',
        }]

        with app.app_context():
            archivo1 = self._crear_excel(datos)
            resultado1 = importar_excel(archivo1)
            assert resultado1.movimientos_creados == 1

            archivo2 = self._crear_excel(datos)
            resultado2 = importar_excel(archivo2)
            assert resultado2.movimientos_creados == 0

            total = Movimiento.query.count()
            assert total == 1

    def test_detectar_gtff(self, app, db_session):
        """Debe detectar GTFF en la etiqueta."""
        datos = [{
            'FECHA': '2026-01-20',
            'CODIGO DEL EGRESO': 10,
            'CODIGO DEL INGRESO': '',
            'CONCEPTO DEL EGRESO': 'Gasto Personal',
            'DEBITOS': 80000,
            'CREDITOS': 0,
            'ETIQUETA': 'GTFF',
            'OBSERVACIONES': '',
        }]
        archivo = self._crear_excel(datos)

        with app.app_context():
            importar_excel(archivo)
            mov = Movimiento.query.first()
            assert mov.centro_costo == 'GTFF'

    def test_importar_ingreso(self, app, db_session):
        """Debe importar correctamente un ingreso."""
        datos = [{
            'FECHA': '2026-01-25',
            'CODIGO DEL EGRESO': '',
            'CODIGO DEL INGRESO': 'A',
            'CONCEPTO DEL INGRESO': 'Venta Producto',
            'DEBITOS': 0,
            'CREDITOS': 300000,
            'ETIQUETA': '',
            'DETALLE': 'Cliente ABC',
        }]
        archivo = self._crear_excel(datos)

        with app.app_context():
            resultado = importar_excel(archivo)
            assert resultado.movimientos_creados == 1

            mov = Movimiento.query.first()
            assert mov.tipo == 'INGRESO'
            assert mov.monto == Decimal('300000')

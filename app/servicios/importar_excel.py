from dataclasses import dataclass, field
from datetime import datetime, date
from decimal import Decimal, InvalidOperation
import logging
import pandas as pd
from app.extensiones import db
from app.modelos import Rubro, Movimiento

logger = logging.getLogger(__name__)


@dataclass
class ResultadoImportacion:
    movimientos_creados: int = 0
    rubros_creados: int = 0
    filas_omitidas: int = 0
    errores: list[str] = field(default_factory=list)


def _procesar_fecha(fecha_raw) -> date:
    """Parsea fecha desde varios formatos de Excel."""
    try:
        if isinstance(fecha_raw, datetime):
            return fecha_raw.date()
        if isinstance(fecha_raw, date):
            return fecha_raw
        return pd.to_datetime(fecha_raw).date()
    except (ValueError, TypeError):
        logger.warning("No se pudo parsear la fecha: %r, usando hoy", fecha_raw)
        return date.today()


def _limpiar_columna(texto) -> str:
    """Normaliza texto de columna: mayúsculas, sin tildes, sin espacios extra."""
    if not texto:
        return ''
    resultado = str(texto).upper().strip()
    reemplazos = {'Á': 'A', 'É': 'E', 'Í': 'I', 'Ó': 'O', 'Ú': 'U'}
    for original, limpio in reemplazos.items():
        resultado = resultado.replace(original, limpio)
    return resultado


def _encontrar_fila_encabezado(df_raw: pd.DataFrame) -> int:
    """Auto-detecta la fila de encabezado buscando FECHA + CODIGO."""
    for i, row in df_raw.iterrows():
        texto_fila = str(row.values).upper()
        if 'FECHA' in texto_fila and 'CODIGO' in texto_fila:
            return i
    return 0


def importar_excel(archivo) -> ResultadoImportacion:
    """Importa movimientos desde un archivo Excel. Transacción única."""
    resultado = ResultadoImportacion()

    # Leer sin encabezado para detectar la fila correcta
    df_raw = pd.read_excel(archivo, header=None)
    fila_encabezado = _encontrar_fila_encabezado(df_raw)

    # Re-leer con el encabezado correcto
    archivo.seek(0)
    df = pd.read_excel(archivo, header=fila_encabezado)
    df.columns = [_limpiar_columna(c) for c in df.columns]

    nuevos_movimientos = []
    nuevos_rubros_cache = {}  # cache para evitar queries repetidos

    for idx, row in df.iterrows():
        try:
            # Datos básicos
            cod_egreso = row.get('CODIGO DEL EGRESO')
            cod_ingreso = row.get('CODIGO DEL INGRESO')
            etiqueta = str(row.get('ETIQUETA', row.get('CENTRO DE COSTO', ''))).upper()
            fecha_raw = row.get('FECHA')
            debito = row.get('DEBITOS', 0)
            credito = row.get('CREDITOS', 0)

            # Concepto General vs Detalle Específico
            concepto = str(row.get('CONCEPTO DEL EGRESO', row.get('CONCEPTO DEL INGRESO', 'Varios')))

            detalle_especifico = ""
            if pd.notna(debito) and float(debito) > 0:
                detalle_especifico = str(row.get('OBSERVACIONES', row.get('DETALLE', '')))
            elif pd.notna(credito) and float(credito) > 0:
                detalle_especifico = str(row.get('DETALLE', row.get('OBSERVACIONES', '')))

            if detalle_especifico == 'nan':
                detalle_especifico = ""

            # Determinar monto, tipo y código
            monto = Decimal('0')
            tipo = ''
            codigo_usar = ''

            if pd.notna(debito) and float(debito) > 0:
                monto = Decimal(str(float(debito)))
                tipo = 'EGRESO'
                codigo_usar = str(int(cod_egreso)) if pd.notna(cod_egreso) else ''
            elif pd.notna(credito) and float(credito) > 0:
                monto = Decimal(str(float(credito)))
                tipo = 'INGRESO'
                codigo_usar = str(cod_ingreso).strip() if pd.notna(cod_ingreso) else ''

            if monto <= 0 or not codigo_usar:
                resultado.filas_omitidas += 1
                continue

            # Buscar o crear rubro
            rubro = nuevos_rubros_cache.get(codigo_usar)
            if not rubro:
                rubro = Rubro.query.filter_by(codigo_oficial=codigo_usar).first()

            if not rubro:
                rubro = Rubro(
                    codigo_oficial=codigo_usar,
                    nombre=concepto[:140],
                    tipo=tipo,
                    es_real=True,
                )
                db.session.add(rubro)
                db.session.flush()  # Para obtener el ID sin hacer commit
                nuevos_rubros_cache[codigo_usar] = rubro
                resultado.rubros_creados += 1

            # Centro de costo
            centro = 'GTFF' if ('GTFF' in etiqueta or 'GTFF' in concepto.upper()) else 'OFICINA'

            # Verificar duplicados
            fecha_procesada = _procesar_fecha(fecha_raw)
            existe = Movimiento.query.filter_by(
                fecha=fecha_procesada,
                monto=monto,
                rubro_id=rubro.id,
                descripcion=concepto[:100],
            ).first()

            if not existe:
                nuevo_mov = Movimiento(
                    fecha=fecha_procesada,
                    descripcion=concepto[:100],
                    detalle=detalle_especifico[:200],
                    monto=monto,
                    tipo=tipo,
                    centro_costo=centro,
                    rubro_id=rubro.id,
                )
                db.session.add(nuevo_mov)
                resultado.movimientos_creados += 1
            else:
                resultado.filas_omitidas += 1

        except Exception as e:
            logger.warning("Error en fila %s: %s", idx, e)
            resultado.errores.append(f"Fila {idx}: {e}")
            resultado.filas_omitidas += 1

    # Un solo commit para toda la importación
    db.session.commit()
    return resultado

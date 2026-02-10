from io import BytesIO
import pandas as pd
from openpyxl.utils import get_column_letter
from app.modelos import Movimiento


def exportar_movimientos_a_excel(movimientos: list[Movimiento]) -> BytesIO:
    """Exporta una lista de movimientos a un archivo Excel en memoria."""
    datos = []
    for m in movimientos:
        datos.append({
            'Fecha': m.fecha,
            'Centro Costo': m.centro_costo,
            'Tipo': m.tipo,
            'Código Rubro': m.rubro.codigo_oficial,
            'Concepto General': m.rubro.nombre,
            'Descripción Detallada': f"{m.descripcion} - {m.detalle or ''}",
            'Es Real': 'SÍ' if m.rubro.es_real else 'NO (Puente)',
            'Monto': float(m.monto),  # pandas necesita float para formato
        })

    df = pd.DataFrame(datos)
    output = BytesIO()

    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Reporte Filtrado')
        worksheet = writer.sheets['Reporte Filtrado']

        # Auto-ajustar ancho de columnas
        for col_name in df.columns:
            col_idx = df.columns.get_loc(col_name) + 1
            if len(df) > 0:
                max_len = max(
                    df[col_name].astype(str).map(len).max(),
                    len(str(col_name)),
                )
            else:
                max_len = len(str(col_name))
            worksheet.column_dimensions[get_column_letter(col_idx)].width = max_len + 2

    output.seek(0)
    return output

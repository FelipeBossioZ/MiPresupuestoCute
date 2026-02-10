from enum import Enum


class TipoMovimiento(str, Enum):
    INGRESO = 'INGRESO'
    EGRESO = 'EGRESO'


class CentroCosto(str, Enum):
    OFICINA = 'OFICINA'
    GTFF = 'GTFF'


class EstadoAlerta(str, Enum):
    VERDE = 'verde'
    AMARILLO = 'amarillo'
    ROJO = 'rojo'


class EstadoCuenta(str, Enum):
    PENDIENTE = 'PENDIENTE'
    PAGADA = 'PAGADA'
    COBRADA = 'COBRADA'
    VENCIDA = 'VENCIDA'

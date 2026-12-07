# NAUTILUS-V6 | ENCABEZADO ACADEMICO
# Institucion: Tecnologico Nacional de Mexico, Campus Leon
# Materia: Sistemas Programables
# Periodo: Agosto - Diciembre 2026
# Proyecto: NAUTILUS-V6
# Equipo: 11
# Integrantes:
#   Gonzalez Valderrama Carla Navil
#   Torres Juarez Fabian
#   Campos Govea Johan Yohed
# Archivo: firmware/core/gps.py

"""Decodificación pura de sentencias NMEA GGA con checksum obligatorio."""


def _coordinate(value, hemisphere, degrees, limit):
    if hemisphere not in (('N', 'S') if degrees == 2 else ('E', 'W')):
        raise ValueError('Hemisferio inválido')
    if len(value) < degrees + 2 or not value[:degrees + 2].isdigit():
        raise ValueError('Coordenada inválida')
    rest = value[degrees + 2:]
    if rest and (rest[0] != '.' or not rest[1:].isdigit()):
        raise ValueError('Coordenada inválida')
    deg = int(value[:degrees])
    minutes = float(value[degrees:])
    if minutes >= 60 or deg > limit or (deg == limit and minutes != 0):
        raise ValueError('Coordenada fuera de rango')
    result = deg + minutes / 60
    return -result if hemisphere in ('S', 'W') else result


def parse_gga(sentence):
    """Devuelve dict de fix, None si es otra sentencia; ValueError si es inválida."""
    if isinstance(sentence, bytes):
        try:
            sentence = sentence.decode('ascii')
        except UnicodeError:
            raise ValueError('NMEA no ASCII')
    if not sentence.startswith('$') or sentence.count('*') != 1:
        raise ValueError('Formato NMEA inválido')
    body, checksum = sentence[1:].split('*')
    if len(checksum) != 2 or any(c not in '0123456789abcdefABCDEF' for c in checksum):
        raise ValueError('Checksum inválido')
    actual = 0
    for char in body:
        actual ^= ord(char)
    if actual != int(checksum, 16):
        raise ValueError('Checksum incorrecto')
    fields = body.split(',')
    if len(fields[0]) != 5 or fields[0][2:] != 'GGA':
        return None
    if len(fields) < 10 or not fields[6].isdigit():
        raise ValueError('GGA incompleta')
    quality = int(fields[6])
    if quality == 0:
        return {'fix': False, 'latitude_deg': None, 'longitude_deg': None,
                'quality': 0, 'satellites': None, 'altitude_m': None}
    if not 1 <= quality <= 8:
        raise ValueError('Calidad de fix inválida')
    lat = _coordinate(fields[2], fields[3], 2, 90)
    lon = _coordinate(fields[4], fields[5], 3, 180)
    if not fields[7].isdigit() or int(fields[7]) > 99:
        raise ValueError('Satélites inválidos')
    altitude = None
    if fields[9]:
        if len(fields) < 11 or fields[10] != 'M':
            raise ValueError('Unidad de altitud inválida')
        altitude = float(fields[9])
        if not -float('inf') < altitude < float('inf'):
            raise ValueError('Altitud inválida')
    return {'fix': True, 'latitude_deg': lat, 'longitude_deg': lon,
            'quality': quality, 'satellites': int(fields[7]), 'altitude_m': altitude}

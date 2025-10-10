# Modulo de gestion de funciones y ventas en MovieTime

funciones = []
ventas = []

def registrar_funcion(codigo, nombre, hora, precio):
    funcion = {
        "codigo": codigo,
        "nombre": nombre,
        "hora": hora,
        "precio": precio
    }
    funciones.append(funcion)
    return funcion

def listar_funciones():
    return funciones

def vender_boletos(codigo, cantidad):
    funcion = next((f for f in funciones if f['codigo'] == codigo), None)
    if not funcion:
        return None
    total = cantidad * funcion['precio']
    venta = {"codigo": codigo, "cantidad": cantidad, "total": total}
    ventas.append(venta)
    return venta

def resumen_ventas():
    total_boletos = sum(v['cantidad'] for v in ventas)
    total_ventas = sum(v['total'] for v in ventas)
    return {
        "total_boletos": total_boletos,
        "total_ventas": total_ventas,
        "ventas": ventas
    }

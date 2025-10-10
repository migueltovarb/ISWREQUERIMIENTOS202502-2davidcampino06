import funciones

#funciones que permiten que nuestro programa funcione de manera correcta

def registrar_funcion():
	codigo = input("Codigo de la función: ")
	nombre = input("Nombre de la película: ")
	hora = input("Hora de la función: ")
	precio = float(input("Precio del boleto: "))
	funciones.registrar_funcion(codigo, nombre, hora, precio)
	print("Función registrada correctamente.\n")

def mostrar_funciones():
	lista = funciones.listar_funciones()
	if not lista:
		print("No hay funciones registradas.\n")
		return
	print("Funciones disponibles:")
	for f in lista:
		print(f"Código: {f['codigo']} | Película: {f['nombre']} | Hora: {f['hora']} | Precio: ${f['precio']}")
	print()

def vender_boletos():
	mostrar_funciones()
	codigo = input("Ingrese el código de la función para vender boletos: ")
	cantidad = int(input("Cantidad de boletos a vender: "))
	venta = funciones.vender_boletos(codigo, cantidad)
	if not venta:
		print("Función no encontrada.\n")
		return
	print(f"Venta realizada. Total a pagar: ${venta['total']}\n")

def mostrar_total_ventas():
	resumen = funciones.resumen_ventas()
	print(f"Total de boletos vendidos: {resumen['total_boletos']}")
	print(f"Total de ventas realizadas: ${resumen['total_ventas']}\n")

def mostrar_resumen_ventas():
	resumen = funciones.resumen_ventas()
	print("--- Resumen de ventas del día ---")
	print(f"Total de boletos vendidos: {resumen['total_boletos']}")
	print(f"Total de ventas: ${resumen['total_ventas']}")
	print("Detalle de ventas:")
	for v in resumen['ventas']:
		print(f"Función: {v['codigo']} | Boletos: {v['cantidad']} | Total: ${v['total']}")
	print()
def menu():
	while True:
		print("--- MovieTime ---")
		print("1. Registrar función")
		print("2. Mostrar funciones")
		print("3. Vender boletos")
		print("4. Mostrar total de ventas")
		print("5. Resumen de ventas del día")
		print("6. Salir")
		opcion = input("Seleccione una opción: ")
		if opcion == "1":
			registrar_funcion()
		elif opcion == "2":
			mostrar_funciones()
		elif opcion == "3":
			vender_boletos()
		elif opcion == "4":
			mostrar_total_ventas()
		elif opcion == "5":
			mostrar_resumen_ventas()
		elif opcion == "6":
			print("¡Gracias por usar MovieTime!")
			break
		else:
			print("Opción inválida.\n")

if __name__ == "__main__":
	menu()

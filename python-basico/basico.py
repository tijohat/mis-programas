# Mi primer programa en Python
# Para ejecutarlo: botón ▷ arriba a la derecha en Visual Studio Code

# 1. Variables: guardan datos
nombre = input("¿Cómo te llamas? ")
edad = int(input("¿Cuántos años tienes? "))   # int() convierte el texto en número

# 2. Mostrar un mensaje: la f permite meter variables entre llaves {}
print(f"\nHola, {nombre}. En 2030 tendrás unos {edad + 4} años.")

# 3. Condición: decide según el caso
if edad >= 18:
    print("Eres mayor de edad.")
else:
    print("Eres menor de edad.")

# 4. Lista y ciclo: repite una acción por cada elemento
lenguajes = ["Python", "JavaScript", "PHP"]
print("\nLenguajes para practicar:")
for numero, lenguaje in enumerate(lenguajes, start=1):
    print(f"  {numero}. {lenguaje}")


# 5. Función: un bloque que puedes reutilizar
def promedio(notas):
    return sum(notas) / len(notas)


mis_notas = [6.5, 7.0, 5.8]
print(f"\nPromedio de {mis_notas}: {promedio(mis_notas):.1f}")

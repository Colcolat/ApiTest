import fastapi
from colorama import init
from fastapi import FastAPI, HTTPException, status, Header
from pydantic import BaseModel
from typing import List, Optional
import os
import json
import requests
import random

app = FastAPI(title="PokéDex chidota de JJ")

ARCHIVO_DB = "Pokedex_DB"

CLAVE_SECRETA = "Pokenenas2026"

# FUNCIÓN 1: Leer el archivo JSON del disco duro y cargarlo a la RAM
def cargar_pokedex() -> dict: # Obligo a mi función a devolver SIEMPRE un dicccionario
    """Devuelve la PokeDex en un diccionario de Python"""
    # Si el archivo no existe, devuelve un diccionario vacío
    if not os.path.exists(ARCHIVO_DB):
        return {}

    # Guardián y portal para acceder al archivo plno del disco duro
    with open(ARCHIVO_DB, "r", encoding="utf-8") as f:
        # CARGAR el archivo plano a la ram como un archivo vivo
        datos_texto = json.load(f)
        # Conversion de seguridad: JSON convierte los ID a str ("1", "2"...)
        # Regresar los ID a int (1, 2, ...) para mantener la compatibilidad con la API
        return {int(k): v for k, v in datos_texto.items()}

# FUNCIÓN 2: Tomar los cambios de la RAM y guardarlos en el JSON del disco duro
def guardar_pokedex(pokedex_actualizada: dict):
    # Guardian y portal para acceder al archivo plan del disco duro
    with open(ARCHIVO_DB, "w", encoding="utf-8") as f:
        #ensure_ascii e indent hacen que el JSON sea legible para humanos
        json.dump(pokedex_actualizada, f, ensure_ascii=False, indent=4)


class Pokemon(BaseModel):
    id: int # Este campo ahora es vital!!!
    nombre: str
    tipo: List[str]
    nivel: int
    habilidad: str
    movimiento: List[str]
    ataque: int
    defensa: int

class PokemonParcial(BaseModel):
    id: int | None = None
    nombre: str | None = None
    tipo: List[str] | None = None
    nivel: int | None = None
    habilidad: str | None = None
    movimiento: List[str] | None = None
    ataque: int | None = None
    defensa: int | None = None

@app.get("/")
def leer_raiz():
    return {"mensaje": "Checa mi pokedex mamaleis, mi nombre de JJ y mi pokemon favorito es Rayquaza"}

    #@app.get("/pokemones")
    #def obtener_todos():
    return pokedex

# SESION 5 ENDPOINT CATALOGO
@app.get("/pokemons/catalogo")
def catalogo_pokemon(page: int = 1, size: int = 3):

    if page <= 0 or size <= 0:
        raise HTTPException(
            status_code=400,
            detail="Los valores de página y tamaño deben ser mayores a cero."
        )

    pokedex_local = cargar_pokedex()

    pokedex_lista = list(pokedex_local.items())

    inicio = (page - 1) * size
    fin = inicio + size

    resultado = dict(pokedex_lista[inicio:fin])

    return {
        "pagina_actual": page,
        "tamano_pagina": size,
        "resultado": resultado
    }

# Ejemplo de Path Parameter
@app.get("/pokemons/{pokemon_id}")
def obtener_por_id(pokemon_id: int):
    # 1. Cargar los datos reales desde el disco duro hasta la RAM
    pokedex_local = cargar_pokedex()
    if pokemon_id not in pokedex_local:
        raise HTTPException(status_code=404, detail=f"¡El Pokémon con el ID #{pokemon_id} no existe en esta región!")
    return pokedex_local[pokemon_id]

# Ejemplo de Query Parameter
@app.get("/pokemons")
# 1. Añadimos limit y offset con valores por defecto
def obtener_todos_los_pokemon(
        tipo: str = None,
        habilidad: str = None,
        limit: int = 5,
        offset: int = 0
):
    # 2. Empezamos con la base de datos completa
    # ANTES: resultados = pokedex (Leía la variable global de la RAM)
    # AHORA: Leer directamente la base de datos REAL del disco duro
    pokedex_real  = cargar_pokedex()
    resultados = pokedex_real

    # --- CAPA 1: LÓGICA DE NEGOCIO ---

    if tipo:
        tipo_existe = any(tipo.capitalize() in p["tipo"] for p in pokedex_real.values())
        if not tipo_existe:
            raise HTTPException(
                status_code=404,
                detail=f"No existe ningún Pokémon de tipo {tipo.capitalize()} en la PokéDex..."
            )
        resultados = {id: p for id, p in resultados.items() if tipo.capitalize() in p["tipo"]}

    if habilidad:
        hab_existe = any(habilidad.lower() == p["habilidad"].lower() for p in pokedex_real.values())
        if not hab_existe:
            raise HTTPException(
                status_code=404,
                detail=f"No existe ningún Pokémon con la habilidad '{habilidad}' en la PokéDex..."
            )
        resultados = {id: p for id, p in resultados.items() if habilidad.lower() == p["habilidad"].lower()}

    if not resultados:
        mensaje_error = "No se encontraron Pokémon"
        if tipo:
            mensaje_error += f" de tipo {tipo.capitalize()}"
        if habilidad:
            mensaje_error += f" con la habilidad '{habilidad}'"
        raise HTTPException(
            status_code=404,
            detail=f"{mensaje_error} en la PokéDex..."
        )

    # --- CAPA2: PAGINACIÓN ---
    # Convetimos el diccionario a una lista para poder seleccionarla
    pokedex_a_lista = list(resultados.items())

    # Aplicar el slicing y volver a empaquetar como diccionario
    resultados_paginados = dict(pokedex_a_lista[offset : offset + limit])

    # Devolver los metadatos y los resultados filtrados
    return {
        "total_coincidencias": len(resultados),
        "limit_pagina": limit,
        "desplazamiento": offset,
        "resultados": resultados_paginados
    }

# Endpoint para REGISTRAR un nuevo Pokemon
@app.post("/pokemons", status_code=status.HTTP_201_CREATED)
def registrar_nuevo_pokemon(
        nuevo_pokemon: Pokemon,
        x_api_key: Optional[str] = Header(None)
):
    # VALIDACIÓN DE SEGURIDAD
    if x_api_key != CLAVE_SECRETA:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail= "Acceso denegado para registrar pokemon"
        )
    # 1. Cargar la data actual del archivo JSON plano
    pokedex_local = cargar_pokedex()

    # 2. Extraer el ID real que el usuario nos mando en el playload
    nuevo_id = nuevo_pokemon.id

    # VALIDACIÓN de si el ID ya esta ocupado
    if nuevo_id in pokedex_local:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"¡Ya existe un Pokémon registrado con el ID #{nuevo_id}! Se trata de {pokedex_local[nuevo_id]['nombre']}"
        )

    # Añadir un nuevo Pokemon a la Pokedex
    # 4. Insertamos el nuevo registro usando el ID real
    pokedex_local[nuevo_id] = nuevo_pokemon.model_dump(exclude = {"id"}) # OJITO CON EL ID DUPLICADO

    # 5. Guardamos los cambios en el disco duro (PERSISTENCIA SEGURA)
    guardar_pokedex(pokedex_local)

    return {
        "mensaje": f"¡Ya está! El Pokémon {pokedex_local[nuevo_id]['nombre']} con el ID#{nuevo_id} ha sido añadido a la PokéDex exitosamente",
        "datos": pokedex_local[nuevo_id]
    }

# Endpoint para actualizar por completo un pokemon en la pokedex

@app.put("/pokemons/{pokemon_id}")

def actualizar_pokemon_completo(pokemon_id: int, datos_actualizados: Pokemon):
    pokedex_local = cargar_pokedex()
    if pokemon_id not in pokedex_local:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail= f"No existe ningun pokemon con el ID #{pokemon_id} en la PokeDex"        )

    pokedex_local[pokemon_id] = datos_actualizados.model_dump()
    guardar_pokedex(pokedex_local)

    return{
        "mensaje: Reemplazo total completado con éxito."
        "datos": pokedex_local[pokemon_id]
    }


# Endpoint para actualizar parcialmente un pokemon en la PokeDex

@app.patch("/pokemons/{pokemon_id}")

def actualizar_pokemon_parcial(pokemon_id: int, datos_actualizados: PokemonParcial):

    pokedex_local = cargar_pokedex()

    if pokemon_id not in pokedex_local:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail= f"No existe ningun pokemon con el ID #{pokemon_id} en la PokeDex"        )

    datos_a_actualizar = datos_actualizados.model_dump(exclude_unset=True)

    for llave, valor in datos_a_actualizar.items():
        pokedex_local[pokemon_id][llave] = valor

        guardar_pokedex(pokedex_local)

    return {
        "mensaje": f"Actualización parcial exitosa.",
        "datos": pokedex_local[pokemon_id]
    }

# Endpoint para liberar (eliminar) un pokemon de la PokeDex

@app.delete("/pokemons/{pokemon_id}")
def liberar_pokemon(
        pokemon_id: int,
        x_api_key: Optional[str] = Header(None)
):

    # VALIDACIÓN DE SEGURIDAD
    if x_api_key != CLAVE_SECRETA:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail= "Acceso denegado para eliminar pokemon"
        )
    # 1. Cargar la data actual del archivo JSON plano a un archivo vivo en la RAM
    pokedex_local = cargar_pokedex()

    if pokemon_id not in pokedex_local:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail= f"No existe ningun pokemon con el ID #{pokemon_id} en la PokeDex")


    # LO QUE SE PIDIÓ
    if pokemon_id in [1, 2, 3]:
        nombre_inicial = pokedex_local[pokemon_id]["nombre"]
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"¡Acción prohibida! El Pokémon inicial {nombre_inicial} no puede ser liberado de la base de datos."
        )

    # 2. Eliminamos el pokemon de la pokede utilizando .pop()
    pokemon_liberado = pokedex_local.pop(pokemon_id)
    nombre = pokemon_liberado['nombre']

    guardar_pokedex(pokedex_local)

    return {
        "mensaje": f"Adiós, {nombre}! Pokemon liberado correctamente"
    }

# Endpoint para consultar información desde internet
@app.get("/investigar/{nombre}", response_model=Pokemon)
def investigar_pokemon_externo(nombre: str):
    # Armar la URL apuntando al servidor externo pokeapi.co
    url_externa = f"https://pokeapi.co/api/v2/pokemon/{nombre.lower()}"

    # Nuestro servidor hace una llamada GET hacia internet
    respuesta = requests.get(url_externa)

    # Verificar si el servidor externo no devolvió un 200
    if respuesta.status_code != status.HTTP_200_OK:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No hay información de {nombre.capitalize()} en la PokeAPI"
        )

    # Convertir la respuesta a un diccionario de Python
    datos = respuesta.json()

    # Extraemos solo lo que queremos del JSON gigante
    resumen = {
        "id": datos["id"],
        "nombre": datos["name"].capitalize(),
        "nivel": random.randint(1, 100),
        "habilidad": datos["abilities"][0]["ability"]["name"],
        "movimiento": [movimiento["move"]["name"] for movimiento in datos["moves"][:4]],
        "ataque":  datos["stats"][1]["base_stat"],
        "defensa": datos["stats"][2]["base_stat"],
        "tipo": [tipo["type"]["name"] for tipo in datos["types"]]
    }

    return resumen
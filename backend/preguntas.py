from flask import Blueprint, g, jsonify, request

from backend.auth import token_required
from backend.db import db
from bson import ObjectId


proyectos_bp = Blueprint('preguntas', __name__)
proyectos_col = db['preguntas']


def authorized_user_id(data):
    usuario_id = data.get('usuario_id') if isinstance(data, dict) else None
    if not usuario_id:
        return None, (jsonify({"error": "Se requiere usuario_id."}), 400)
    if str(usuario_id) != g.auth_user_id:
        return None, (jsonify({"error": "No autorizado para este usuario."}), 403)
    try:
        return ObjectId(usuario_id), None
    except Exception:
        return None, (jsonify({"error": "El ID de usuario no es válido."}), 400)


@proyectos_bp.route('/preguntas/<usuario_id>', methods=['GET'])
@token_required()
def obtener_proyectos(usuario_id):
    if str(usuario_id) != g.auth_user_id:
        return jsonify({"error": "No autorizado para consultar estas preguntas."}), 403
    try:
        proyectos = list(proyectos_col.find({"usuario_id": ObjectId(g.auth_user_id)}))
        for proyecto in proyectos:
            proyecto['_id'] = str(proyecto['_id'])
            proyecto['usuario_id'] = str(proyecto['usuario_id'])
        return jsonify(proyectos), 200
    except Exception as error:
        return jsonify({"error": str(error)}), 500


@proyectos_bp.route('/preguntas', methods=['POST'])
@token_required()
def crear_proyecto():
    try:
        data = request.get_json(silent=True)
        usuario_id, error_response = authorized_user_id(data)
        if error_response:
            return error_response

        pregunta = {
            "nombre": data.get("nombre"),
            "descripcion": data.get("descripcion"),
            "dificultad": data.get("dificultad"),
            "imagen": data.get("imagen"),
            "opciones": data.get("opciones"),
            "respuesta_correcta": data.get("respuesta_correcta"),
            "usuario_id": usuario_id,
            "fecha_creacion": data.get("fecha_creacion"),
            "tiempo": data.get("tiempo")
        }
        result = proyectos_col.insert_one(pregunta)
        return jsonify({"mensaje": "Pregunta creada", "id": str(result.inserted_id)}), 201
    except Exception as error:
        return jsonify({"error": str(error)}), 500


@proyectos_bp.route('/preguntas/del/<proyecto_id>', methods=['DELETE'])
@token_required()
def eliminar_proyecto(proyecto_id):
    try:
        result = proyectos_col.delete_one({
            "_id": ObjectId(proyecto_id),
            "usuario_id": ObjectId(g.auth_user_id)
        })
        if result.deleted_count == 1:
            return jsonify({"mensaje": "Pregunta eliminada"}), 200
        return jsonify({"error": "Pregunta no encontrada"}), 404
    except Exception as error:
        return jsonify({"error": str(error)}), 500


@proyectos_bp.route('/preguntas/update/<pregunta_id>', methods=['PUT'])
@token_required()
def actualizar_pregunta(pregunta_id):
    try:
        data = request.get_json(silent=True)
        usuario_id, error_response = authorized_user_id(data)
        if error_response:
            return error_response

        nueva_data = {
            "nombre": data.get("nombre"),
            "descripcion": data.get("descripcion"),
            "dificultad": data.get("dificultad"),
            "imagen": data.get("imagen"),
            "opciones": data.get("opciones"),
            "respuesta_correcta": data.get("respuesta_correcta"),
            "usuario_id": usuario_id,
            "fecha_creacion": data.get("fecha_creacion"),
            "tiempo": data.get("tiempo")
        }

        result = proyectos_col.update_one(
            {
                "_id": ObjectId(pregunta_id),
                "usuario_id": ObjectId(g.auth_user_id)
            },
            {"$set": nueva_data}
        )
        if result.matched_count == 0:
            return jsonify({"error": "Pregunta no encontrada"}), 404
        return jsonify({"mensaje": "Pregunta actualizada correctamente"}), 200
    except Exception as error:
        return jsonify({"error": str(error)}), 500


@proyectos_bp.route('/preguntas/ver/<pregunta_id>', methods=['GET'])
@token_required()
def obtener_pregunta(pregunta_id):
    try:
        pregunta = proyectos_col.find_one({
            "_id": ObjectId(pregunta_id),
            "usuario_id": ObjectId(g.auth_user_id)
        })
        if not pregunta:
            return jsonify({"error": "Pregunta no encontrada"}), 404
        pregunta['_id'] = str(pregunta['_id'])
        pregunta['usuario_id'] = str(pregunta['usuario_id'])
        return jsonify(pregunta), 200
    except Exception as error:
        return jsonify({"error": str(error)}), 500

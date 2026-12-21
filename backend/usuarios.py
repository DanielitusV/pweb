from flask import Blueprint, g, jsonify, request
from backend.auth import (
    TokenConfigurationError,
    create_access_token,
    token_lifetime_seconds,
    token_required,
)
from backend.db import db
from bson import ObjectId
import bcrypt

usuarios_bp = Blueprint('usuarios_bp', __name__)
usuarios_col = db['usuarios']


def hash_password(password):
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())


def check_password(password, hashed):
    return bcrypt.checkpw(password.encode('utf-8'), hashed)


def public_user(usuario):
    return {
        '_id': str(usuario['_id']),
        'nombre': usuario['nombre'],
        'rol': usuario['rol']
    }


def auth_response(usuario, mensaje, scope='access'):
    try:
        access_token = create_access_token(usuario['_id'], scope=scope)
    except TokenConfigurationError as error:
        return jsonify({'error': str(error)}), 503

    return jsonify({
        'mensaje': mensaje,
        'usuario': public_user(usuario),
        'access_token': access_token,
        'token_type': 'Bearer',
        'expires_in': token_lifetime_seconds(scope)
    }), 200


@usuarios_bp.route('/usuarios/registrar', methods=['POST'])
def registrar_usuario():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'Envía los datos del usuario en formato JSON.'}), 400

    nombre = data.get('nombre')
    password = data.get('password')

    if not nombre or not password:
        return jsonify({'error': 'Es obligatorio colocar un nombre y contraseña'}), 400

    if usuarios_col.find_one({'nombre': nombre, 'rol': 'profesor'}):
        return jsonify({'error': 'El nombre ya fue registrado'}), 409

    usuario = {
        '_id': ObjectId(),
        'nombre': nombre,
        'rol': 'profesor',
        'password': hash_password(password)
    }
    try:
        access_token = create_access_token(usuario['_id'])
    except TokenConfigurationError as error:
        return jsonify({'error': str(error)}), 503

    usuarios_col.insert_one(usuario)
    return jsonify({
        'mensaje': 'Usuario registrado',
        'usuario': public_user(usuario),
        'access_token': access_token,
        'token_type': 'Bearer',
        'expires_in': token_lifetime_seconds()
    }), 201


@usuarios_bp.route('/usuarios/ingresar', methods=['POST'])
def ingresar_usuario():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'Envía los datos del usuario en formato JSON.'}), 400

    nombre = data.get('nombre')
    password = data.get('password')

    if not nombre:
        return jsonify({'error': 'Nombre requerido'}), 400

    usuario = usuarios_col.find_one({'nombre': nombre, 'rol': 'profesor'})
    if not usuario:
        return jsonify({'error': 'Este usuario no existe'}), 404

    if 'password' not in usuario or not usuario['password']:
        try:
            access_token = create_access_token(usuario['_id'], scope='password_setup')
        except TokenConfigurationError as error:
            return jsonify({'error': str(error)}), 503

        return jsonify({
            'usuario_id': str(usuario['_id']),
            'usuario': public_user(usuario),
            'access_token': access_token,
            'token_type': 'Bearer',
            'expires_in': token_lifetime_seconds('password_setup'),
            'debe_actualizar_password': True,
            'mensaje': 'Debe actualizar su contraseña'
        }), 200

    if not password:
        return jsonify({'error': 'Contraseña requerida'}), 400

    if not check_password(password, usuario['password']):
        return jsonify({'error': 'Usuario o Contraseña Incorrectos'}), 401

    return auth_response(usuario, 'Usuario ingresado correctamente')


@usuarios_bp.route('/usuarios/cambiar_password', methods=['POST'])
@token_required(allowed_scopes=('access', 'password_setup'))
def cambiar_password():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'Envía los datos en formato JSON.'}), 400

    usuario_id = data.get('usuario_id')
    password = data.get('password')
    if not usuario_id or not password:
        return jsonify({'error': 'ID de usuario y contraseña requerida'}), 400
    if str(usuario_id) != g.auth_user_id:
        return jsonify({'error': 'No autorizado para cambiar esta contraseña.'}), 403

    try:
        object_id = ObjectId(usuario_id)
    except Exception:
        return jsonify({'error': 'El ID de usuario no es válido.'}), 400

    result = usuarios_col.update_one(
        {'_id': object_id},
        {'$set': {'password': hash_password(password)}}
    )
    if result.matched_count != 1:
        return jsonify({'error': 'No se encontró el usuario.'}), 404

    usuario = usuarios_col.find_one({'_id': object_id})
    try:
        access_token = create_access_token(object_id)
    except TokenConfigurationError as error:
        return jsonify({'error': str(error)}), 503

    return jsonify({
        'mensaje': 'Contraseña actualizada exitosamente',
        'usuario': public_user(usuario),
        'access_token': access_token,
        'token_type': 'Bearer',
        'expires_in': token_lifetime_seconds()
    }), 200

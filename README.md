# Interaquiz — editor de preguntas interactivas

Interaquiz permite a docentes crear, editar y gestionar preguntas tipo rompecabezas a partir de imágenes. Está pensada para actividades educativas lúdicas y visuales.

## Funciones

- Registro e inicio de sesión de profesores.
- Creación, edición, consulta y eliminación de preguntas.
- Preguntas con imagen, cuatro opciones, respuesta correcta, dificultad y tiempo.
- Rompecabezas interactivos para practicar las preguntas.
- Almacenamiento en MongoDB Atlas.
- Interfaz adaptable a computadoras y dispositivos móviles.

## Tecnologías

- Frontend: HTML, CSS y JavaScript.
- API: Python, Flask y Flask-CORS.
- Base de datos: MongoDB Atlas.
- Imágenes de preguntas: ImgBB.

## Instalación local

Requisitos: Python 3.12 o posterior, Git y una base MongoDB Atlas.

1. Clona el repositorio y entra en la carpeta:

```bash
git clone https://github.com/DanielitusV/pweb.git
cd pweb
```

2. Crea y activa un entorno virtual:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

3. Instala las dependencias:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

4. Crea la configuración local y edita `.env`:

```bash
cp .env.example .env
```

Configura `MONGO_URI` con la URI de MongoDB Atlas, incluyendo el nombre de la base de datos. Genera un secreto de autenticación:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Copia el resultado en `AUTH_TOKEN_SECRET`. No compartas ni subas `.env` al repositorio. En MongoDB Atlas, autoriza la dirección IP desde la que se ejecutará el servidor.

5. Inicia la aplicación:

```bash
python server.py
```

Abre [http://localhost:5000](http://localhost:5000).

## Inicio de sesión y API

El inicio de sesión usa el nombre de usuario y contraseña registrados. Si las credenciales son correctas, la API entrega un token Bearer firmado que la interfaz envía en las operaciones de preguntas. Los endpoints de preguntas y cambio de contraseña responden `401 No autorizado` cuando falta un token válido. El token dura una hora por defecto; se puede cambiar con `AUTH_TOKEN_TTL_SECONDS`. El token de configuración de contraseña inicial dura cinco minutos.

El token se firma con `AUTH_TOKEN_SECRET`, que debe contener al menos 32 caracteres. Si falta esa variable, la API no emite tokens.

## Deploy local con Docker en Linux

Requisitos: Docker Engine y el complemento Docker Compose.

1. Crea y configura `.env` como se indica en Instalación local.
2. Construye e inicia el contenedor:

```bash
docker compose up --build -d
```

3. Abre [http://localhost:5000](http://localhost:5000). Para ver los registros:

```bash
docker compose logs -f
```

Detén el contenedor con:

```bash
docker compose down
```

MongoDB Atlas sigue alojando los datos; el contenedor necesita conectividad saliente y permiso de red en la lista de acceso de Atlas. Para un servidor web, configura `MONGO_URI` y `AUTH_TOKEN_SECRET` como variables de entorno y ejecuta Gunicorn con `gunicorn --bind 0.0.0.0:${PORT:-5000} server:app`. El frontend usa el mismo origen para las llamadas a la API.

## Datos de prueba

| Usuario | Contraseña |
| --- | --- |
| Daniel | danielitus |
| Bruno | Qwerty123 |
| Sebastian | qwerty123 |

## Documentación detallada

Consulta [INSTALL.md](./INSTALL.md) para configurar MongoDB Atlas, importar datos de ejemplo y exponer una instancia mediante Ngrok.

## Estructura

```text
pweb/
├── assets/                 # Imágenes e iconos
├── backend/                # API Flask, autenticación y acceso a MongoDB
├── css/                    # Estilos
├── db/                     # Datos JSON de ejemplo
├── docs/                   # Archivos para importar datos
├── js/                     # Lógica de interfaz
├── views/                  # Vistas HTML
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── server.py
└── README.md
```

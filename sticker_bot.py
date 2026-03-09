"""
Bot Privado de Stickers - Versión para principiantes
Creado especialmente para ti - Marzo 2026
"""

import os
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from PIL import Image
import io
import tempfile

# ============================================
# CONFIGURACIÓN INICIAL (LO ÚNICO QUE DEBES CAMBIAR)
# ============================================

# Aquí pondrás el token de tu bot (te lo da @BotFather)
BOT_TOKEN = "8735390381:AAH2CeY0QNksUsyPBXXTq4Z3FxWkPBB9q7Q"  # <--- CAMBIA ESTO

# Aquí pondrás tu ID de usuario de Telegram (para que solo tú uses el bot)
# Para obtenerlo: habla con @userinfobot y te dará un número
TU_ID = 1236104247  # <--- CAMBIA ESTO POR TU NÚMERO

# ============================================
# CONFIGURACIÓN DE LOGS (para ver qué hace el bot)
# ============================================

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ============================================
# ESTADO DEL USUARIO (para recordar en qué paso está)
# ============================================

# Aquí guardaremos temporalmente los datos mientras el usuario crea un pack
user_data = {}

# ============================================
# COMANDO /start
# ============================================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Mensaje de bienvenida cuando alguien inicia el bot"""
    user_id = update.effective_user.id
    
    # Verificamos si es el dueño (tú)
    if user_id != TU_ID:
        await update.message.reply_text(
            "❌ Lo siento, este bot es privado y solo su dueño puede usarlo."
        )
        return
    
    await update.message.reply_text(
        "🎨 *¡Bienvenido a tu Bot Creador de Stickers!*\n\n"
        "Conmigo puedes crear packs de stickers fácilmente.\n\n"
        "📸 *¿Cómo funciona?*\n"
        "1. Envía varias fotos a la vez (como álbum)\n"
        "2. Yo las redimensionaré automáticamente\n"
        "3. Te pediré un nombre para tu pack\n"
        "4. ¡Y listo! Tendrás tu pack público\n\n"
        "Para empezar, usa /nuevopack",
        parse_mode="Markdown"
    )

# ============================================
# COMANDO /nuevopack
# ============================================

async def nuevo_pack(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Inicia el proceso de creación de un nuevo pack"""
    user_id = update.effective_user.id
    
    # Verificamos si es el dueño
    if user_id != TU_ID:
        return
    
    # Inicializamos el estado del usuario
    user_data[user_id] = {
        'step': 'esperando_fotos',
        'fotos': [],
        'nombre_pack': None,
        'titulo_pack': None
    }
    
    await update.message.reply_text(
        "📸 *Paso 1: Envía las fotos*\n\n"
        "Ahora envía **varias fotos a la vez** (selecciona varias y envíalas como álbum).\n"
        "Yo las iré guardando y procesando.\n\n"
        "Cuando termines, escribe /listo",
        parse_mode="Markdown"
    )

# ============================================
# RECIBIR FOTOS (MÚLTIPLES A LA VEZ)
# ============================================

async def recibir_fotos(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Procesa las fotos que envía el usuario"""
    user_id = update.effective_user.id
    
    # Solo procesamos si el usuario está en el proceso y es el dueño
    if user_id != TU_ID or user_id not in user_data:
        return
    
    # Verificamos que esté en el paso correcto
    if user_data[user_id]['step'] != 'esperando_fotos':
        return
    
    # Telegram puede enviar varias fotos en un mismo mensaje (álbum)
    if update.message.photo:
        # Tomamos la foto de mayor calidad (la última de la lista)
        foto = update.message.photo[-1]
        
        # Descargamos la foto
        file = await context.bot.get_file(foto.file_id)
        
        # Guardamos el file_id para procesarlo después
        user_data[user_id]['fotos'].append({
            'file_id': foto.file_id,
            'file': file
        })
        
        # Confirmamos al usuario (solo cada 3 fotos para no ser molestos)
        if len(user_data[user_id]['fotos']) % 3 == 0:
            await update.message.reply_text(
                f"✅ Llevo {len(user_data[user_id]['fotos'])} fotos guardadas. "
                "Sigue enviando más o escribe /listo cuando termines."
            )

# ============================================
# COMANDO /listo
# ============================================

async def listo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Termina la recepción de fotos y pide el nombre del pack"""
    user_id = update.effective_user.id
    
    if user_id != TU_ID or user_id not in user_data:
        return
    
    if user_data[user_id]['step'] != 'esperando_fotos':
        return
    
    cantidad = len(user_data[user_id]['fotos'])
    
    if cantidad == 0:
        await update.message.reply_text(
            "❌ No has enviado ninguna foto. Envía algunas y luego escribe /listo"
        )
        return
    
    # Cambiamos al siguiente paso
    user_data[user_id]['step'] = 'esperando_nombre'
    
    await update.message.reply_text(
        f"📦 *Paso 2: Nombre del pack*\n\n"
        f"Has enviado {cantidad} fotos. ¡Perfecto!\n\n"
        f"Ahora necesito dos cosas:\n"
        f"1. **Nombre corto** (solo letras, números y guiones bajos, sin espacios)\n"
        f"   Ejemplo: mis_mascotas\n\n"
        f"2. **Título** (el nombre visible, puede tener espacios)\n"
        f"   Ejemplo: Mis Mascotas Favoritas\n\n"
        f"Envíalo así: `/nombre mis_mascotas | Mis Mascotas Favoritas`\n\n"
        f"*Importante*: El nombre corto debe terminar en `_by_elnombrede_tu_bot`\n"
        f"Pero no te preocupes, yo lo añadiré automáticamente.",
        parse_mode="Markdown"
    )

# ============================================
# RECIBIR EL NOMBRE DEL PACK
# ============================================

async def recibir_nombre(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Recibe el nombre del pack y crea los stickers"""
    user_id = update.effective_user.id
    
    if user_id != TU_ID or user_id not in user_data:
        return
    
    if user_data[user_id]['step'] != 'esperando_nombre':
        return
    
    texto = update.message.text
    
    # Verificamos el formato
    if '|' not in texto:
        await update.message.reply_text(
            "❌ Formato incorrecto. Debe ser: `/nombre mis_mascotas | Mis Mascotas Favoritas`"
        )
        return
    
    # Separamos nombre corto y título
    partes = texto.split('|')
    nombre_corto = partes[0].strip().replace('/nombre', '').strip()
    titulo = partes[1].strip()
    
    # Validamos el nombre corto (solo letras, números y guión bajo)
    import re
    if not re.match(r'^[a-zA-Z0-9_]+$', nombre_corto):
        await update.message.reply_text(
            "❌ El nombre corto solo puede contener letras, números y guiones bajos. Sin espacios."
        )
        return
    
    # Añadimos el sufijo obligatorio con el nombre de tu bot
    # El nombre de tu bot lo obtendremos del contexto
    bot_username = context.bot.username
    nombre_completo = f"{nombre_corto}_by_{bot_username}"
    
    # Guardamos los datos
    user_data[user_id]['nombre_corto'] = nombre_completo
    user_data[user_id]['titulo'] = titulo
    
    # Informamos que empezamos el proceso
    await update.message.reply_text(
        f"⚙️ *Creando tu pack* `{titulo}`...\n\n"
        f"Procesando {len(user_data[user_id]['fotos'])} imágenes. "
        f"Esto puede tomar unos segundos...",
        parse_mode="Markdown"
    )
    
    # Procesamos las imágenes y creamos el pack
    await procesar_y_crear_pack(update, context, user_id)

# ============================================
# PROCESAR IMÁGENES Y CREAR EL PACK
# ============================================

async def procesar_y_crear_pack(update: Update, context: ContextTypes.DEFAULT_TYPE, user_id):
    """Función principal que procesa las imágenes y crea el pack"""
    
    datos = user_data[user_id]
    fotos = datos['fotos']
    nombre_completo = datos['nombre_corto']
    titulo = datos['titulo']
    
    try:
        # PASO 1: Procesar la primera imagen (para crear el pack)
        primera_foto = fotos[0]
        file = await context.bot.get_file(primera_foto['file_id'])
        
        # Descargamos la imagen
        image_bytes = await file.download_as_bytearray()
        
        # Procesamos con PIL (redimensionar a 512x512)
        img = Image.open(io.BytesIO(image_bytes))
        
        # Convertir a RGBA si no tiene canal alfa
        if img.mode != 'RGBA':
            img = img.convert('RGBA')
        
        # Redimensionar manteniendo proporción y rellenando con transparente
        img.thumbnail((512, 512), Image.Resampling.LANCZOS)
        
        # Crear un lienzo de 512x512 transparente
        new_img = Image.new('RGBA', (512, 512), (0, 0, 0, 0))
        
        # Pegar la imagen redimensionada centrada
        x = (512 - img.width) // 2
        y = (512 - img.height) // 2
        new_img.paste(img, (x, y), img if img.mode == 'RGBA' else None)
        
        # Guardar en un archivo temporal
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp_file:
            temp_path = tmp_file.name
            new_img.save(temp_path, 'PNG')
        
        # Subir el sticker para obtener un file_id
        with open(temp_path, 'rb') as f:
            uploaded_file = await context.bot.upload_sticker_file(
                user_id=user_id,
                sticker=f,
                sticker_format="static"
            )
        
        # Crear el pack con el primer sticker
        emojis = "🧩"  # Emoji por defecto (se puede mejorar después)
        
        await context.bot.create_new_sticker_set(
            user_id=user_id,
            name=nombre_completo,
            title=titulo,
            stickers=[
                {
                    "sticker": uploaded_file.file_id,
                    "emoji_list": [emojis],
                    "format": "static"
                }
            ]
        )
        
        # Eliminar el archivo temporal
        os.unlink(temp_path)
        
        # PASO 2: Añadir el resto de stickers (si hay más de uno)
        if len(fotos) > 1:
            await update.message.reply_text(
                f"✅ Pack creado. Ahora añadiendo los {len(fotos)-1} stickers restantes..."
            )
            
            for i, foto_data in enumerate(fotos[1:], 1):
                try:
                    # Procesar cada imagen igual que la primera
                    file = await context.bot.get_file(foto_data['file_id'])
                    image_bytes = await file.download_as_bytearray()
                    
                    img = Image.open(io.BytesIO(image_bytes))
                    if img.mode != 'RGBA':
                        img = img.convert('RGBA')
                    
                    img.thumbnail((512, 512), Image.Resampling.LANCZOS)
                    new_img = Image.new('RGBA', (512, 512), (0, 0, 0, 0))
                    x = (512 - img.width) // 2
                    y = (512 - img.height) // 2
                    new_img.paste(img, (x, y), img if img.mode == 'RGBA' else None)
                    
                    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp_file:
                        temp_path = tmp_file.name
                        new_img.save(temp_path, 'PNG')
                    
                    with open(temp_path, 'rb') as f:
                        uploaded_file = await context.bot.upload_sticker_file(
                            user_id=user_id,
                            sticker=f,
                            sticker_format="static"
                        )
                    
                    # Añadir al pack existente
                    await context.bot.add_sticker_to_set(
                        user_id=user_id,
                        name=nombre_completo,
                        sticker={
                            "sticker": uploaded_file.file_id,
                            "emoji_list": ["🧩"],
                            "format": "static"
                        }
                    )
                    
                    os.unlink(temp_path)
                    
                except Exception as e:
                    await update.message.reply_text(f"⚠️ Error con sticker {i+1}: {str(e)}")
        
        # ÉXITO
        enlace = f"https://t.me/addstickers/{nombre_completo}"
        
        await update.message.reply_text(
            f"🎉 *¡PACK CREADO CON ÉXITO!*\n\n"
            f"**Título:** {titulo}\n"
            f"**Stickers:** {len(fotos)}\n\n"
            f"🔗 **Enlace público:**\n{enlace}\n\n"
            f"Pruébalo haciendo clic en el enlace o compártelo con quien quieras.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("📦 Ver Pack", url=enlace)]
            ])
        )
        
        # Limpiar datos del usuario
        del user_data[user_id]
        
    except Exception as e:
        await update.message.reply_text(
            f"❌ *Error al crear el pack:*\n`{str(e)}`\n\n"
            f"Inténtalo de nuevo con /nuevopack",
            parse_mode="Markdown"
        )
        logger.error(f"Error creando pack: {e}")

# ============================================
# MANEJADOR DE ERRORES Y MENSAJES NO RECONOCIDOS
# ============================================

async def mensaje_no_reconocido(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Para cualquier mensaje que no entendamos"""
    user_id = update.effective_user.id
    
    if user_id != TU_ID:
        return
    
    await update.message.reply_text(
        "❓ No entendí ese comando.\n\n"
        "Usa /start para ver las instrucciones o /nuevopack para empezar."
    )

# ============================================
# FUNCIÓN PRINCIPAL - ARRANQUE DEL BOT
# ============================================

def main():
    """Punto de entrada: configura y arranca el bot"""
    
    # Crear la aplicación
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Añadir manejadores de comandos
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("nuevopack", nuevo_pack))
    application.add_handler(CommandHandler("listo", listo))
    
    # Manejador para fotos
    application.add_handler(MessageHandler(filters.PHOTO, recibir_fotos))
    
    # Manejador para mensajes de texto (para recibir el nombre)
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, recibir_nombre))
    
    # Manejador para cualquier otro mensaje
    application.add_handler(MessageHandler(filters.ALL, mensaje_no_reconocido))
    
    # Arrancar el bot
    print("🤖 Bot iniciado. Presiona Ctrl+C para detener.")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
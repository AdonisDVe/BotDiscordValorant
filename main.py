import os
import discord 
import aiohttp
import asyncio # <--- Importación necesaria para mantener el bot activo
from discord.ext import commands
from discord import app_commands
from dotenv import load_dotenv
from pathlib import Path

# ==========================================
# 1. CONFIGURACIÓN Y VARIABLES DE ENTORNO
# ==========================================

env_path = Path(__file__).parent / ".env"
if env_path.exists():
    load_dotenv(dotenv_path=env_path)

TOKEN = os.getenv('DISCORD_TOKEN')
API_KEY = os.getenv('VALORANT_API_KEY')

if not TOKEN or not API_KEY:
 
    print("❌ ERROR: No se pudieron cargar DISCORD_TOKEN o VALORANT_API_KEY")
else:
    print("✅ Variables cargadas correctamente.")

# Configuración de Intents (Permisos requeridos por Discord)
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.presences = True

# ==========================================
# 2. CLASE PRINCIPAL DEL BOT (PROGRAMACIÓN ASÍNCRONA)
# ==========================================
class DiscordBotMentor(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        print("⏳ Sincronizando comandos de barra (Slash Commands)...")
        await self.tree.sync()
        print("✅ ¡Slash Commands sincronizados con Discord!")

    async def on_ready(self):
        print(f"🤖 ¡Mentor Bot en línea! Autenticado como: {self.user}")

bot = DiscordBotMentor()

# ==========================================
# 3. COMANDOS DE BARRA (SLASH COMMANDS)
# ==========================================

@bot.tree.command(name="hola", description="El bot te saluda amigablemente")
async def hola(interaction: discord.Interaction):
    await interaction.response.send_message(f"¡Hola, {interaction.user.mention}! Sistema listo y optimizado.")


@bot.tree.command(name="tracker", description="Consulta las estadísticas y rango competitivo de Valorant")
@app_commands.describe(nombre="Nombre en Riot (ej. Spectre644)", tag="Tag de Riot sin el # (ej. 6164)")
async def tracker(interaction: discord.Interaction, nombre: str, tag: str):
    # Deferimos la respuesta: le avisa a Discord que procesaremos datos externos 
    # y evita que el comando expire a los 3 segundos.
    await interaction.response.defer()
    
    nombre_limpio = nombre.strip()
    tag_limpio = tag.replace("#", "").strip()
    headers = {"Authorization": API_KEY}
    
    async with aiohttp.ClientSession() as session:
        try:
            # --- PASO 1: Obtener datos de la cuenta y detectar la región automáticamente ---
            url_account = f"https://api.henrikdev.xyz/valorant/v1/account/{nombre_limpio}/{tag_limpio}"
            
            async with session.get(url_account, headers=headers) as resp_account:
                if resp_account.status != 200:
                    await interaction.followup.send(f"❌ No encontré la cuenta `{nombre_limpio}#{tag_limpio}`. Revisa las mayúsculas o el tag.")
                    return
                
                data_account = await resp_account.json()
                region_detectada = data_account['data']['region']  # Ejemplo: "na", "eu", "latam"
                nivel = data_account['data']['account_level']
            
            # --- PASO 2: Obtener el Rango (MMR) usando la región detectada dinámicamente (Cambiado a v2) ---
            url_mmr = f"https://api.henrikdev.xyz/valorant/v2/mmr/{region_detectada}/{nombre_limpio}/{tag_limpio}"
            
            async with session.get(url_mmr, headers=headers) as resp_mmr:
                rango = "Sin Clasificar"
                rango_maximo = "Sin Datos"  # Variable nueva para el rango máximo
                elo = 0
                imagen_rango = None
                
                if resp_mmr.status == 200:
                    data_mmr = await resp_mmr.json()
                    rango_data = data_mmr.get('data', {})
                    
                    if rango_data:
                        rango = rango_data.get('currenttierpatched', 'Sin Clasificar')
                        elo = rango_data.get('ranking_in_tier', 0)
                        # Extraemos la imagen miniatura del rango que nos da la API
                        images = rango_data.get('images', {})
                        imagen_rango = images.get('small') if images else None
                        
                        # Extraemos el rango histórico máximo de la v2
                        highest_rank_data = rango_data.get('highest_rank', {})
                        rango_maximo = highest_rank_data.get('patched_tier', 'Sin Datos')

            # --- PASO 3: Diseñar el Embed Visual Profesional ---
            embed = discord.Embed(
                title=f"📊 Perfil Competitivo: {nombre_limpio}#{tag_limpio}",
                color=discord.Color.red()
            )
            embed.add_field(name="🌍 Región", value=region_detectada.upper(), inline=True)
            embed.add_field(name="🎯 Nivel de Cuenta", value=nivel, inline=True)
            embed.add_field(name="🏆 Rango Actual", value=rango, inline=True)
            embed.add_field(name="⚡ Clasificación (RR)", value=f"{elo} RR", inline=True)
            embed.add_field(name="🥇 Rango Máximo Histórico", value=rango_maximo, inline=True) # Campo nuevo añadido
            
            if imagen_rango:
                embed.set_thumbnail(url=imagen_rango)
                
            embed.set_footer(text="Developed by Dartolico")
            
            # Respondemos usando el followup correspondiente al defer previo
            await interaction.followup.send(embed=embed)

        except Exception as e:
            print(f"Error crítico en comando tracker: {e}")
            await interaction.followup.send("⚠️ Ocurrió un problema de conexión al consultar los servidores de Riot.")

# ==========================================
# 4. ENCESTRADO Y LANZAMIENTO DEL BOT
# ==========================================
async def main():
    async with bot:
        await bot.start(TOKEN)

if __name__ == "__main__":
    if TOKEN and API_KEY:
        try:
            asyncio.run(main())
        except KeyboardInterrupt:
            # Esto maneja el cierre limpio
            pass
    else:
        print("❌ ERROR: TOKEN o API_KEY faltantes.")
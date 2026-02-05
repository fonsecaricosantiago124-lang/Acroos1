import discord
from discord.ext import commands
import aiohttp
import random
import requests
import time
import asyncio
from discord.ui import View, Button
from discord.ext.commands import BucketType
import json
from discord.ui import Select
import asyncio
import os
import webserver

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
if not DISCORD_TOKEN:
    print("ERROR: No se encontró el token de Discord en las variables de entorno.")
    exit(1)

intents = discord.Intents.default()
intents.message_content = True



bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)

# Evento para saber si el bot se conecta correctamente
@bot.event
async def on_ready():
    print(f'✅ Bot conectado como {bot.user}')

# Comando personalizado de ayuda
@bot.command(name="help")
async def help_command(ctx):
    embed = discord.Embed(
        title="✨ Menú de Ayuda - Across Bot ✨",
        description="Descubre todos los comandos disponibles, organizados por categoría. ¡Explora y diviértete!",
        color=discord.Color.purple()
    )
    embed.set_thumbnail(url="https://cdn-icons-png.flaticon.com/512/188/188987.png")
    embed.add_field(
        name="🛡️ Moderación",
        value=(
            "`!purge <n>` — Borra mensajes masivamente.\n"
            "`!ban @usuario [razón]` — Banea a un usuario.\n"
            "`!unban <usuario#0000>` — Desbanea a un usuario.\n"
            "`!kick @usuario [razón]` — Expulsa a un usuario.\n"
            "`!mute @usuario [minutos]` — Silencia a un usuario.\n"
            "`!unmute @usuario` — Quita el silencio a un usuario."
        ),
        inline=False
    )
    embed.add_field(
        name="🎮 Interactivos",
        value=(
            "`!pokemon <nombre>` — Muestra información de un Pokémon.\n"
            "`!pokelist` — Lista todos los Pokémon con paginación.\n"
            "`!pb` — Batalla Pokémon rápida para ganar recompensas.\n"
            "`!pbr` — Batalla Pokémon con opción de captura.\n"
            "`!pvp @usuario` — Reta a otro usuario a un duelo Pokémon.\n"
            "`!event` — Participa en eventos especiales."
        ),
        inline=False
    )
    embed.add_field(
        name="💰 Otros útiles",
        value=(
            "`!shop` — Compra objetos en la tienda Pokémon.\n"
            "`!menu [@usuario]` — Muestra tu inventario o el de otro usuario.\n"
            "`!ranking [pokemon/pvp]` — Ranking de capturas o victorias."
        ),
        inline=False
    )
    embed.set_footer(text="Usa los comandos con el prefijo ! | Disfruta tu aventura Pokémon ✨")
    await ctx.send(embed=embed)

INVENTARIO_FILE = 'inventario.json'

def cargar_inventario():
    if not os.path.exists(INVENTARIO_FILE):
        return {}
    with open(INVENTARIO_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)

def guardar_inventario(data):
    with open(INVENTARIO_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

@bot.command()
async def pokemon(ctx, *, nombre: str = None):
    if not nombre or not nombre.strip():
        embed = discord.Embed(
            title="❓ Cómo usar el comando !pokemon",
            description="Escribe `!pokemon <nombre>` para ver información de un Pokémon.\n\nEjemplo: `!pokemon pikachu`",
            color=discord.Color.light_grey()
        )
        embed.set_footer(text="PokéDex Across Bot | Powered by PokéAPI")
        await ctx.send(embed=embed)
        return
    def tiene_mega_evolucion(species_data):
        # Heurística: buscar en 'varieties' si hay alguna forma con 'mega' en el nombre
        for variety in species_data.get('varieties', []):
            if 'mega' in variety['pokemon']['name']:
                return True
        return False

    import aiohttp
    # Normalizar nombres especiales
    nombre_original = nombre.lower().strip()
    nombre = nombre_original
    # Mega evoluciones
    if nombre.startswith('mega '):
        nombre = nombre.replace('mega ', '')
        if nombre.endswith(' x'):
            nombre = nombre.replace(' x', '-mega-x')
        elif nombre.endswith(' y'):
            nombre = nombre.replace(' y', '-mega-y')
        else:
            nombre = nombre + '-mega'
    # Eternamax
    elif nombre.startswith('eternamax '):
        nombre = nombre.replace('eternamax ', '') + '-eternamax'
    # Otras formas especiales (puedes agregar más reglas aquí)
    nombre = nombre.replace(' ', '-')
    # Colores por tipo principal
    colores_tipo = {
        "normal": 0xA8A77A,
        "fire": 0xEE8130,
        "water": 0x6390F0,
        "electric": 0xF7D02C,
        "grass": 0x7AC74C,
        "ice": 0x96D9D6,
        "fighting": 0xC22E28,
        "poison": 0xA33EA1,
        "ground": 0xE2BF65,
        "flying": 0xA98FF3,
        "psychic": 0xF95587,
        "bug": 0xA6B91A,
        "rock": 0xB6A136,
        "ghost": 0x735797,
        "dragon": 0x6F35FC,
        "dark": 0x705746,
        "steel": 0xB7B7CE,
        "fairy": 0xD685AD
    }
    tipo_emojis = {
        "water": "<:agua:1467424888506810604>",
        "fairy": "<:hada:1467424927073439960>",
        "poison": "<:veneno:1467424953807802491>",
        "grass": "<:planta:1467424969578250271>",
        "normal": "<:comun:1467424982815608945>",
        "dragon": "<:dragon:1467424995826466817>",
        "ice": "<:hielo:1467425008757510156>",
        "rock": "<:roca:1467425024783679619>",
        "ground": "<:tierra:1467425152986910791>",
        "fire": "<:fuego:1467425039807807540>",
        "steel": "<:acero:1467425060061970482>",
        "dark": "<:siniestro:1467425074960269427>",
        "psychic": "<:psiquico:1467425090718273707>",
        "ghost": "<:fantasma:1467425105058467841>",
        "flying": "<:volador:1467425119684005953>",
        "bug": "<:insecto:1467425173450788936>",
        "electric": "<:electrico:1467425212436840472>",
        "fighting": "🥊"
    }
    # Para species, usar el nombre base (antes de cualquier guion)
    nombre_species = nombre.split('-')[0]
    async with aiohttp.ClientSession() as session:
        async with session.get(f'https://pokeapi.co/api/v2/pokemon/{nombre}') as resp:
            if resp.status != 200:
                await ctx.send(f'❌ No se encontró el Pokémon "{nombre}".')
                return
            poke_data = await resp.json()
        async with session.get(f'https://pokeapi.co/api/v2/pokemon-species/{nombre_species}') as resp:
            if resp.status != 200:
                await ctx.send(f'❌ No se pudo obtener información de especie para "{nombre_species}".')
                return
            species_data = await resp.json()
        # Sprite
        sprite = poke_data['sprites']['front_default']
        # Stats
        stats = poke_data['stats']
        stats_text = '\n'.join([f"**{s['stat']['name'].capitalize()}**: {s['base_stat']}" for s in stats])
        # Tipos
        tipos = [t['type']['name'].capitalize() for t in poke_data['types']]
        tipos_text = ', '.join(tipos)
        tipo_principal = poke_data['types'][0]['type']['name']
        color_embed = colores_tipo.get(tipo_principal, 0x43B581)
        emoji_tipo = tipo_emojis.get(tipo_principal, '')
        # Evolución
        tiene_evolucion = False
        nombre_evolucion = 'Ninguna'
        nivel_evolucion = None
        if species_data.get('evolution_chain'):
            evo_chain_url = species_data['evolution_chain']['url']
            async with session.get(evo_chain_url) as evo_resp:
                if evo_resp.status == 200:
                    evo_chain = await evo_resp.json()
                    chain = evo_chain['chain']
                    current = chain
                    found = False
                    while True:
                        if current['species']['name'] == nombre:
                            found = True
                            break
                        if current['evolves_to']:
                            current = current['evolves_to'][0]
                        else:
                            break
                    if found and current['evolves_to']:
                        tiene_evolucion = True
                        evo_data = current['evolves_to'][0]
                        nombre_evolucion = evo_data['species']['name'].title()
                        detalles = evo_data['evolution_details'][0] if evo_data['evolution_details'] else None
                        if detalles:
                            nivel_evolucion = detalles.get('min_level')
        mega_evo = tiene_mega_evolucion(species_data)
        embed = discord.Embed(
            title=f"{emoji_tipo} **{poke_data['name'].title()}** ✨",
            description=f"**Tipo:** {tipos_text}\n\n**Estadísticas:**\n{stats_text}",
            color=color_embed
        )
        embed.set_thumbnail(url=sprite)
        if tiene_evolucion:
            if nivel_evolucion:
                evo_text = f"✅ **Sí, evolución:** {nombre_evolucion} (Nivel {nivel_evolucion})"
            else:
                evo_text = f"✅ **Sí, evolución:** {nombre_evolucion} (nivel desconocido)"
        else:
            evo_text = "❌ **No tiene evolución**"
        embed.add_field(name="🌱 **¿Tiene evolución?**", value=evo_text, inline=False)
        mega_text = "✅ **Sí tiene mega evolución**" if mega_evo else "❌ **No tiene mega evolución**"
        embed.add_field(name="✨ **¿Mega evolución?**", value=mega_text, inline=False)
        embed.set_footer(text="PokéDex Across Bot | Powered by PokéAPI")
        await ctx.send(embed=embed)

# ...existing code...
@bot.command()
async def ranking(ctx, tipo: str = None):
    """Muestra el ranking de batallas ganadas o de pokémon capturados por usuario."""
    inventario = cargar_inventario()
    ranking_data = []
    if tipo and tipo.lower() == "pokemon":
        # Ranking por cantidad de pokémon capturados
        for user_id, datos in inventario.items():
            pokes = datos.get("pokemones", [])
            ranking_data.append((user_id, len(pokes)))
        ranking_data.sort(key=lambda x: x[1], reverse=True)
        title = "🏆 Ranking de Pokémon capturados"
        desc = "Usuarios con más Pokémon capturados."
        icon = "🐾"
    elif tipo and tipo.lower() == "pvp":
        # Ranking por victorias en PvP
        for user_id, datos in inventario.items():
            wins = datos.get("pvp_ganadas", 0)
            ranking_data.append((user_id, wins))
        ranking_data.sort(key=lambda x: x[1], reverse=True)
        title = "⚔️ Ranking de Batallas PvP Ganadas"
        desc = "Usuarios con más victorias en batallas PvP."
        icon = "🤺"
    else:
        # Ranking por batallas ganadas en pbr
        for user_id, datos in inventario.items():
            wins = datos.get("pbr_ganadas", 0)
            ranking_data.append((user_id, wins))
        ranking_data.sort(key=lambda x: x[1], reverse=True)
        title = "⚔️ Ranking de Batallas Ganadas (PBR)"
        desc = "Usuarios con más victorias en batallas Pokémon."
        icon = "🏅"
    embed = discord.Embed(
        title=title,
        description=desc,
        color=discord.Color.gold() if not tipo or tipo.lower() != "pokemon" else discord.Color.green()
    )
    texto = ""
    for idx, (user_id, valor) in enumerate(ranking_data[:10], 1):
        user = await bot.fetch_user(int(user_id)) if user_id.isdigit() else None
        nombre = user.mention if user else f"ID:{user_id}"
        if tipo and tipo.lower() == "pokemon":
            texto += f"{icon} {idx}. {nombre} — **{valor}** Pokémon\n"
        elif tipo and tipo.lower() == "pvp":
            texto += f"{icon} {idx}. {nombre} — **{valor}** victorias PvP\n"
        else:
            texto += f"{icon} {idx}. {nombre} — **{valor}** victorias\n"
    if not texto:
        texto = "No hay datos para mostrar."
    embed.add_field(name="Top 10", value=texto, inline=False)
    embed.set_footer(text="PokéDex Across Bot | Ranking global")
    await ctx.send(embed=embed)


@bot.command()
async def pokelist(ctx):
    """Lista de todos los Pokémon con paginación interactiva y diseño tipo ficha."""
    tipo_emojis = {
        "normal": "⚪", "fire": "🔥", "water": "💧", "electric": "⚡", "grass": "🍃", "ice": "❄️",
        "fighting": "🥊", "poison": "☠️", "ground": "🌍", "flying": "🕊️", "psychic": "🔮", "bug": "🐞",
        "rock": "🪨", "ghost": "👻", "dragon": "🐉", "dark": "🌑", "steel": "⚙️", "fairy": "🧚"
    }
    rareza_estrellas = {
        "comun": "",
        "poco_comun": "⭐",
        "raro": "⭐⭐",
        "muy_raro": "⭐⭐⭐",
        "legendario": "🌟🌟🌟🌟"
    }
    PAGE_SIZE = 20
    pokes_data = []
    async with aiohttp.ClientSession() as session:
        async with session.get('https://pokeapi.co/api/v2/pokemon?limit=1025') as resp:
            if resp.status != 200:
                await ctx.send('❌ Error al obtener la lista de Pokémon.')
                return
            data = await resp.json()
            all_pokemon = data['results']
        for idx, poke in enumerate(all_pokemon, 1):
            url = poke['url']
            async with session.get(url) as poke_resp:
                if poke_resp.status != 200:
                    tipos = ["?"]
                else:
                    poke_data = await poke_resp.json()
                    tipos = [t['type']['name'] for t in poke_data['types']]
                import re
                match = re.search(r'/pokemon/(\d+)/', url)
                if match:
                    poke_id = int(match.group(1))
                    if poke_id <= 151:
                        rareza = "comun"
                    elif poke_id <= 251:
                        rareza = "poco_comun"
                    elif poke_id <= 386:
                        rareza = "raro"
                    elif poke_id <= 649:
                        rareza = "muy_raro"
                    else:
                        rareza = "legendario"
                else:
                    poke_id = idx
                    rareza = "comun"
                pokes_data.append({"name": poke['name'], "url": url, "tipos": tipos, "id": poke_id, "rareza": rareza})

    class PokelistView(View):
        def __init__(self, pokes, portada_sprite, page=0):
            super().__init__(timeout=120)
            self.pokes = pokes
            self.page = page
            self.portada_sprite = portada_sprite
            self.max_page = (len(pokes) - 1) // PAGE_SIZE
            # Los botones se agregan solo una vez y se habilitan/deshabilitan según la página
            self.prev_button = Button(label="⬅️ Anterior", style=discord.ButtonStyle.secondary, custom_id="prev", disabled=(self.page == 0))
            self.next_button = Button(label="Siguiente ➡️", style=discord.ButtonStyle.secondary, custom_id="next", disabled=(self.page == self.max_page))
            self.prev_button.callback = self.prev
            self.next_button.callback = self.next
            self.add_item(self.prev_button)
            self.add_item(self.next_button)

        async def interaction_check(self, interaction):
            return interaction.user == ctx.author

        @staticmethod
        def get_embed(pokes, portada_sprite, page):
            embed = discord.Embed(
                title=f"✨ PokéDex Nacional ✨ (Página {page+1})",
                description="Lista de todos los Pokémon con tipo y rareza.",
                color=discord.Color.blurple()
            )
            start = page * PAGE_SIZE
            end = start + PAGE_SIZE
            lista_pokes = []
            for idx, poke in enumerate(pokes[start:end], start+1):
                nombre = poke['name'].title()
                url = poke['url']
                tipos = poke.get('tipos', ["?"])
                emoji_tipo = " ".join([tipo_emojis.get(t, "❓") for t in tipos])
                poke_id = poke.get('id', idx)
                rareza = poke.get('rareza', "comun")
                estrellas = rareza_estrellas[rareza]
                lista_pokes.append(f"`#{poke_id:03}` {emoji_tipo} **{nombre}** {estrellas}")
            embed.add_field(name=f"Pokémon ({start+1}-{min(end,len(pokes))})", value="\n".join(lista_pokes), inline=False)
            embed.add_field(name="Total Nacional", value=f"{len(pokes)} Pokémon", inline=True)
            embed.add_field(name="Tipos", value=" ".join(set(tipo_emojis.values())), inline=True)
            embed.set_footer(text="PokéDex Across Bot | Powered by PokéAPI")
            return embed

        async def prev(self, interaction):
            if self.page > 0:
                self.page -= 1
                new_view = PokelistView(self.pokes, self.portada_sprite, self.page)
                await interaction.response.edit_message(embed=self.get_embed(self.pokes, self.portada_sprite, self.page), view=new_view)

        async def next(self, interaction):
            if self.page < self.max_page:
                self.page += 1
                new_view = PokelistView(self.pokes, self.portada_sprite, self.page)
                await interaction.response.edit_message(embed=self.get_embed(self.pokes, self.portada_sprite, self.page), view=new_view)

    view = PokelistView(pokes_data, None, page=0)
    embed = PokelistView.get_embed(pokes_data, None, 0)
    await ctx.send(embed=embed, view=view)
# --- Comando interactivo de tienda ---
@bot.command()
async def shop(ctx):
    precios = {
        "pokebolas": {"nombre": "Pokébola", "precio": 100, "emoji": "<:pokeball:1467336778150314105>"},
        "super_ball": {"nombre": "Super Ball", "precio": 250, "emoji": "<:superball:1467336845875744879>"},
        "ultra_ball": {"nombre": "Ultra Ball", "precio": 500, "emoji": "<:ultraball:1467336881287991593>"},
        "master_ball": {"nombre": "Master Ball", "precio": 4000, "emoji": "<:masterball:1467336678690787472>"},
        "evo_ball": {"nombre": "Evo Ball", "precio": 2000, "emoji": "<:evoball:1467336811654418442>"},
        "mega_evo": {"nombre": "Mega Evo", "precio": 15000, "emoji": "<:megaevo:1467951770369261711>"}
    }
    class ShopView(View):
        def __init__(self, user_id):
            super().__init__(timeout=60)
            self.user_id = user_id
            nuevos_emojis = {
                "pokebolas": "<:pokeball:1467336778150314105>",
                "super_ball": "<:superball:1467336845875744879>",
                "ultra_ball": "<:ultraball:1467336881287991593>",
                "master_ball": "<:masterball:1467336678690787472>",
                "evo_ball": "<:evoball:1467336811654418442>",
                "mega_evo": "<:megaevo:1467951770369261711>"
            }
            for key, item in precios.items():
                btn = Button(label=f"Comprar {item['nombre']}", style=discord.ButtonStyle.primary, custom_id=key, emoji=nuevos_emojis.get(key, item['emoji']))
                btn.callback = self.make_callback(key)
                self.add_item(btn)
        def make_callback(self, key):
            async def callback(interaction):
                if interaction.user.id != int(self.user_id):
                    await interaction.response.send_message('Solo puedes comprar desde tu propia tienda.', ephemeral=True)
                    return
                inventario = cargar_inventario()
                if self.user_id not in inventario:
                    inventario[self.user_id] = {"pokebolas": 0, "super_ball": 0, "ultra_ball": 0, "master_ball": 0, "evo_ball": 0, "monedas": 0}
                for clave in ["pokebolas", "super_ball", "ultra_ball", "master_ball", "evo_ball", "monedas"]:
                    if clave not in inventario[self.user_id]:
                        inventario[self.user_id][clave] = 0
                precio = precios[key]["precio"]
                nombre = precios[key]["nombre"]
                if inventario[self.user_id]["monedas"] < precio:
                    await interaction.response.send_message(f'❌ No tienes suficientes monedas para comprar {nombre}.', ephemeral=True)
                    return
                inventario[self.user_id]["monedas"] -= precio
                inventario[self.user_id][key] += 1
                guardar_inventario(inventario)
                await interaction.response.send_message(f'✅ ¡Has comprado 1 {nombre} por {precio} monedas!', ephemeral=True)
            return callback
        async def on_timeout(self):
            try:
                await self.msg.edit(view=None)
            except Exception:
                pass
    user_id = str(ctx.author.id)
    embed = discord.Embed(
        title="🛒 Tienda Pokémon",
        description="¡Compra pokébolas usando tus monedas! Haz clic en el botón para comprar.",
        color=discord.Color.green()
    )
    tienda_text = ""
    for key, item in precios.items():
        tienda_text += f"{item['emoji']} **{item['nombre']}**: {item['precio']} monedas\n"
    embed.add_field(name="Productos disponibles", value=tienda_text, inline=False)
    inventario = cargar_inventario()
    monedas = inventario.get(user_id, {}).get("monedas", 0)
    embed.set_footer(text=f"Tienes {monedas} monedas.")
    view = ShopView(user_id)
    msg = await ctx.send(embed=embed, view=view)
    view.msg = msg

@bot.command()
async def unban(ctx, *, usuario: str):
    perms = ctx.author.guild_permissions
    if not (perms.ban_members or perms.administrator):
        if not usuario.strip():
            embed = discord.Embed(
                title="🔓 Uso del comando unban",
                description="**Desbanea a un usuario del servidor.**\n\nUso: `!unban usuario#1234` o `!unban ID`\nEjemplo: `!unban Pepe#1234`",
                color=discord.Color.red()
            )
            embed.set_footer(text="Solo administradores pueden usar este comando.")
            await ctx.send(embed=embed)
        else:
            embed = discord.Embed(
                title="⛔ Permiso denegado",
                description="No puedes hacer esto. Te hacen falta permisos para desbaneear usuarios.",
                color=discord.Color.dark_red()
            )
            await ctx.send(embed=embed)
        return
    try:
        banned_users = await ctx.guild.bans()
        user_name, user_discriminator = None, None
        if '#' in usuario:
            user_name, user_discriminator = usuario.split('#')
        for ban_entry in banned_users:
            user = ban_entry.user
            if (user_name and user.name == user_name and user.discriminator == user_discriminator) or (str(user.id) == usuario):
                await ctx.guild.unban(user)
                embed = discord.Embed(
                    title="🔓 Usuario desbaneado",
                    description=f"{user.mention} ha sido desbaneado.",
                    color=discord.Color.green()
                )
                await ctx.send(embed=embed)
                return
        await ctx.send("Usuario no encontrado en la lista de baneados.")
    except Exception as e:
        await ctx.send(f"No se pudo desbanear. Error: {e}")

# Manejo de error para el comando unban
@unban.error
async def unban_error(ctx, error):
    if isinstance(error, commands.MissingRequiredArgument):
        embed = discord.Embed(
            title="🔓 Uso del comando unban",
            description="**Desbanea a un usuario del servidor.**\n\nUso: `!unban usuario#1234` o `!unban ID`\nEjemplo: `!unban Pepe#1234`",
            color=discord.Color.red()
        )
        embed.set_footer(text="Solo administradores pueden usar este comando.")
        await ctx.send(embed=embed)
    elif isinstance(error, commands.MissingPermissions):
        embed = discord.Embed(
            title="⛔ Permiso denegado",
            description="🚫 **Te hacen falta permisos para usar este comando.**\n\nSolo usuarios con permisos pueden usar este comando.",
            color=discord.Color.dark_red()
        )
        await ctx.send(embed=embed)
    else:
        await ctx.send(f"Ocurrió un error: {str(error)}")

@bot.command()
async def ban(ctx, miembro: discord.Member = None, *, razon: str = "No especificada"):
    # Permitir a administradores usar el comando aunque no tengan ban_members explícito
    perms = ctx.author.guild_permissions
    if not (perms.ban_members or perms.administrator):
        if miembro is None:
            embed = discord.Embed(
                title="🔨 Uso del comando ban",
                description="**Banea a un usuario del servidor.**\n\nUso: `!ban @usuario [razón]`\nEjemplo: `!ban @Pepe spam`",
                color=discord.Color.red()
            )
            embed.set_footer(text="Solo administradores o moderadores pueden usar este comando.")
            await ctx.send(embed=embed)
        else:
            embed = discord.Embed(
                title="⛔ Permiso denegado",
                description="No puedes hacer esto. Te hacen falta permisos para banear usuarios.",
                color=discord.Color.dark_red()
            )
            await ctx.send(embed=embed)
        return
    if miembro is None:
        embed = discord.Embed(
            title="🔨 Uso del comando ban",
            description="**Banea a un usuario del servidor.**\n\nUso: `!ban @usuario [razón]`\nEjemplo: `!ban @Pepe spam`",
            color=discord.Color.red()
        )
        embed.set_footer(text="Solo administradores o moderadores pueden usar este comando.")
        await ctx.send(embed=embed)
        return
    if ctx.author.id == miembro.id:
        embed = discord.Embed(
            description="⛔ No puedes banearte a ti mismo.",
            color=discord.Color.dark_red()
        )
        await ctx.send(embed=embed)
        return
    # Verificar jerarquía de roles (el bot puede sancionar, pero el usuario no debe poder sancionar a roles iguales o superiores)
    if miembro.top_role >= ctx.author.top_role:
        embed = discord.Embed(
            description=f"⛔ No puedes banear a {miembro.mention} porque tiene un rol igual o superior al tuyo.",
            color=discord.Color.dark_red()
        )
        await ctx.send(embed=embed)
        return
    try:
        await miembro.ban(reason=razon)
        embed = discord.Embed(
            title="🔨 Usuario baneado",
            description=f"{miembro.mention} ha sido baneado.\nRazón: {razon}",
            color=discord.Color.green()
        )
        await ctx.send(embed=embed)
    except discord.Forbidden:
        await ctx.send(embed=discord.Embed(title="⛔ Permiso denegado", description="No tengo permisos suficientes para banear a ese usuario.", color=discord.Color.dark_red()))
    except Exception as e:
        await ctx.send(f"No se pudo banear a {miembro.mention if miembro else 'usuario'}. Error: {e}")

@ban.error
async def ban_error(ctx, error):
    if isinstance(error, commands.MissingRequiredArgument):
        embed = discord.Embed(
            title="🔨 Uso del comando ban",
            description="**Banea a un usuario del servidor.**\n\nUso: `!ban @usuario [razón]`\nEjemplo: `!ban @Pepe spam`",
            color=discord.Color.red()
        )
        embed.set_footer(text="Solo administradores o moderadores pueden usar este comando.")
        await ctx.send(embed=embed)
    elif isinstance(error, commands.MissingPermissions):
        embed = discord.Embed(
            title="⛔ Permiso denegado",
            description="🚫 **Te hacen falta permisos para usar este comando.**\n\nSolo usuarios con permisos pueden usar este comando.",
            color=discord.Color.dark_red()
        )
        await ctx.send(embed=embed)
    else:
        await ctx.send(f"Ocurrió un error: {str(error)}")

@bot.command()
async def purge(ctx, cantidad: int = 50):
    perms = ctx.author.guild_permissions
    if not (perms.manage_messages or perms.administrator):
        if cantidad == 50:
            embed = discord.Embed(
                title="✅ Uso del comando purge",
                description="**Elimina mensajes en el canal.**\n\nUso: `!purge [cantidad]`\nEjemplo: `!purge 10`",
                color=discord.Color.red()
            )
            embed.set_footer(text="Solo administradores pueden usar este comando.")
            await ctx.send(embed=embed)
        else:
            embed = discord.Embed(
                title="⛔ Permiso denegado",
                description="No puedes hacer esto. Te hacen falta permisos para purgar mensajes.",
                color=discord.Color.dark_red()
            )
            await ctx.send(embed=embed)
        return
    if cantidad < 1:
        cantidad = 1
    if cantidad > 50:
        cantidad = 50
    await ctx.channel.purge(limit=cantidad)
    embed = discord.Embed(
        title="✅ Mensajes purgados",
        description=f"Se han eliminado hasta {cantidad} mensajes.",
        color=discord.Color.green()
    )
    await ctx.send(embed=embed, delete_after=3)

# Manejo de error para el comando purge
@purge.error
async def purge_error(ctx, error):
    if isinstance(error, commands.MissingRequiredArgument):
        embed = discord.Embed(
            title="✅ Uso del comando purge",
            description="**Elimina mensajes en el canal.**\n\nUso: `!purge [cantidad]`\nEjemplo: `!purge 10`",
            color=discord.Color.red()
        )
        embed.set_footer(text="Solo administradores pueden usar este comando.")
        await ctx.send(embed=embed)
    elif isinstance(error, commands.MissingPermissions):
        embed = discord.Embed(
            title="⛔ Permiso denegado",
            description="🚫 **Te hacen falta permisos para usar este comando.**\n\nSolo usuarios con permisos pueden usar este comando.",
            color=discord.Color.dark_red()
        )
        await ctx.send(embed=embed)
    else:
        await ctx.send(f"Ocurrió un error: {str(error)}")

@bot.command()
async def pb(ctx):
    import random, time
    import aiohttp
    # import asyncio innecesario, ya está importado globalmente
    fixed_emojis = ['⚡', '🔥', '💧', '🍃', '💥', '🙂']
    inventario = cargar_inventario()
    user_id = str(ctx.author.id)
    now = int(time.time())
    cooldown = 60  # 60 segundos (1 minuto)
    last_pb = inventario.get(user_id, {}).get('last_pb', 0)
    restante = cooldown - (now - last_pb)
    if restante > 0:
        await ctx.send(f"⏳ Espera {restante} segundos antes de volver a usar el comando pb.")
        return
    if user_id not in inventario:
        inventario[user_id] = {}
    inventario[user_id]['last_pb'] = now
    # Sumar victoria pvp al ganador (en pb, el ganador es el usuario)
    id_ganador = user_id
    if id_ganador not in inventario:
        inventario[id_ganador] = {}
    if "pvp_ganadas" not in inventario[id_ganador]:
        inventario[id_ganador]["pvp_ganadas"] = 0
    inventario[id_ganador]["pvp_ganadas"] += 1
    guardar_inventario(inventario)
    try:
        loading_msg = await ctx.send('⚔️ ¡Batalla Pokémon! Cargando...')
        await asyncio.sleep(3)
        await loading_msg.delete()

        # await ctx.send('Depuración: antes de la sesión')
        async with aiohttp.ClientSession() as session:
            async with session.get('https://pokeapi.co/api/v2/pokemon?limit=10000') as resp:
                if resp.status != 200:
                    await ctx.send('❌ Error al obtener la lista de Pokémon de la API.')
                    print('Error: No se pudo obtener la lista de Pokémon')
                    return
                data = await resp.json()
                all_pokemon = data['results']

            # await ctx.send('Depuración: datos de pokémon obtenidos')
            poke_cache = {}
            async def get_pokemon_data(url):
                if url in poke_cache:
                    return poke_cache[url]
                async with session.get(url) as resp:
                    poke_data = await resp.json()
                    poke_cache[url] = poke_data
                    return poke_data

            def get_rarity(poke_url):
                import re
                match = re.search(r'/pokemon/(\d+)/', poke_url)
                if not match:
                    return 'comun'
                poke_id = int(match.group(1))
                if poke_id <= 151:
                    return 'comun'
                elif poke_id <= 251:
                    return 'poco_comun'
                elif poke_id <= 386:
                    return 'raro'
                elif poke_id <= 649:
                    return 'muy_raro'
                else:
                    return 'legendario'
            def get_rarity_by_data(poke_url):
                return get_rarity(poke_url)
            rarity_weights = {
                'comun': 45,
                'poco_comun': 20,
                'raro': 15,
                'muy_raro': 10,
                'legendario': 7
            }
            weighted_pokemon = []
            for poke in all_pokemon:
                rarity = get_rarity(poke['url'])
                weighted_pokemon.extend([poke] * rarity_weights[rarity])

            # await ctx.send('Depuración: weighted_pokemon listo')
            # Elegir Pokémon jugador
            while True:
                import random as pyrand
                if pyrand.random() < 0.02:
                    legendarios = [poke for poke in weighted_pokemon if get_rarity_by_data(poke['url']) == 'legendario']
                    if legendarios:
                        poke1 = pyrand.choice(legendarios)
                        poke1_data = await get_pokemon_data(poke1['url'])
                        poke1_data['legendario_x5'] = True
                        if len(poke1_data['moves']) >= 1:
                            break
                poke1 = random.choice(weighted_pokemon)
                poke1_data = await get_pokemon_data(poke1['url'])
                poke1_data['legendario_x5'] = False
                if len(poke1_data['moves']) >= 1:
                    break
            # await ctx.send('Depuración: poke1 elegido')
            while True:
                if pyrand.random() < 0.02:
                    legendarios = [poke for poke in weighted_pokemon if get_rarity_by_data(poke['url']) == 'legendario']
                    if legendarios:
                        poke2 = pyrand.choice(legendarios)
                        poke2_data = await get_pokemon_data(poke2['url'])
                        poke2_data['legendario_x5'] = True
                        if len(poke2_data['moves']) >= 1:
                            break
                match_type_or_stats = pyrand.random() < 0.4
                if match_type_or_stats:
                    poke1_types = [t['type']['name'] for t in poke1_data['types']]
                    poke1_stats_sum = sum([s['base_stat'] for s in poke1_data['stats']])
                    candidates = []
                    for poke in weighted_pokemon:
                        poke2_data = await get_pokemon_data(poke['url'])
                        poke2_types = [t['type']['name'] for t in poke2_data['types']]
                        poke2_stats_sum = sum([s['base_stat'] for s in poke2_data['stats']])
                        type_match = any(t in poke1_types for t in poke2_types)
                        stats_match = abs(poke2_stats_sum - poke1_stats_sum) <= poke1_stats_sum * 0.1
                        if (type_match or stats_match) and len(poke2_data['moves']) >= 1:
                            poke2_data['legendario_x5'] = False
                            candidates.append((poke, poke2_data))
                    if candidates:
                        poke2, poke2_data = pyrand.choice(candidates)
                        break
                poke2 = random.choice(weighted_pokemon)
                poke2_data = await get_pokemon_data(poke2['url'])
                poke2_data['legendario_x5'] = False
                if len(poke2_data['moves']) >= 1:
                    break
            # await ctx.send('Depuración: poke2 elegido')
            # --- Secuencia de batalla igual que pbr ---
            poke1_rarity = get_rarity_by_data(poke1['url'])
            poke2_rarity = get_rarity_by_data(poke2['url'])
            poke1_sprite = poke1_data['sprites']['front_default']
            poke2_sprite = poke2_data['sprites']['front_default']
            poke1_name = poke1_data['name'].title()
            poke2_name = poke2_data['name'].title()
            poke1_atk = poke1_data['stats'][1]['base_stat']
            poke2_atk = poke2_data['stats'][1]['base_stat']
            poke1_def = poke1_data['stats'][2]['base_stat']
            poke2_def = poke2_data['stats'][2]['base_stat']
            poke1_speed = poke1_data['stats'][5]['base_stat']
            poke2_speed = poke2_data['stats'][5]['base_stat']
            if poke1_data.get('legendario_x5', False):
                poke1_atk *= 5
                poke1_def *= 5
                poke1_speed *= 5
            if poke2_data.get('legendario_x5', False):
                poke2_atk *= 5
                poke2_def *= 5
                poke2_speed *= 5
            rarity_order = ['comun', 'poco_comun', 'raro', 'muy_raro', 'legendario']
            rarity_mods = {
                'comun':       {'hp': 1.0, 'atk': 1.0, 'def': 1.0, 'spd': 1.0, 'move': (0, 0)},
                'poco_comun':  {'hp': 1.2, 'atk': 1.2, 'def': 1.2, 'spd': 1.2, 'move': (3, 3)},
                'raro':        {'hp': 1.5, 'atk': 1.5, 'def': 1.5, 'spd': 1.5, 'move': (6, 6)},
                'muy_raro':    {'hp': 1.8, 'atk': 1.8, 'def': 1.8, 'spd': 1.8, 'move': (10, 10)},
                'legendario':  {'hp': 2.2, 'atk': 2.2, 'def': 2.2, 'spd': 2.2, 'move': (16, 16)}
            }
            poke1_idx = rarity_order.index(poke1_rarity)
            poke2_idx = rarity_order.index(poke2_rarity)
            if poke1_idx > poke2_idx:
                poke1_mod = rarity_mods[poke1_rarity]
                poke2_mod = rarity_mods[poke2_rarity]
                poke1_mod = {k: v*0.8 for k, v in poke1_mod.items() if k != 'move'} | {'move': tuple(x-2 for x in poke1_mod['move'])}
                poke2_mod = {k: v*1.2 for k, v in poke2_mod.items() if k != 'move'} | {'move': tuple(x+2 for x in poke2_mod['move'])}
            elif poke2_idx > poke1_idx:
                poke1_mod = rarity_mods[poke1_rarity]
                poke2_mod = rarity_mods[poke2_rarity]
                poke1_mod = {k: v*1.2 for k, v in poke1_mod.items() if k != 'move'} | {'move': tuple(x+2 for x in poke1_mod['move'])}
                poke2_mod = {k: v*0.8 for k, v in poke2_mod.items() if k != 'move'} | {'move': tuple(x-2 for x in poke2_mod['move'])}
            else:
                poke1_mod = rarity_mods[poke1_rarity]
                poke2_mod = rarity_mods[poke2_rarity]

            async def get_move_info(move, session):
                url = move['move']['url']
                async with session.get(url) as resp:
                    move_data = await resp.json()
                    move_type = move_data['type']['name']
                    move_power = move_data['power'] if move_data['power'] is not None else 30
                    return {
                        'name': move['move']['name'].replace('-', ' ').title(),
                        'type': move_type,
                        'power': move_power
                    }
            poke1_moves_info = await asyncio.gather(*[get_move_info(m, session) for m in poke1_data['moves'][:5]])
            poke2_moves_info = await asyncio.gather(*[get_move_info(m, session) for m in poke2_data['moves'][:5]])
            poke1_moves = []
            poke1_moves_ranges = []
            for i, m in enumerate(poke1_moves_info):
                base_low = 18 + poke1_mod['move'][0]
                base_high = 28 + poke1_mod['move'][1]
                low = random.randint(base_low, base_high)
                high = low + random.randint(10 + poke1_mod['move'][0], 20 + poke1_mod['move'][1])
                poke1_moves.append(f"{fixed_emojis[i]} {m['name']}: {low}-{high} de daño")
                poke1_moves_ranges.append((low, high))
            poke2_moves = []
            poke2_moves_ranges = []
            for i, m in enumerate(poke2_moves_info):
                base_low = 18 + poke2_mod['move'][0]
                base_high = 28 + poke2_mod['move'][1]
                low = random.randint(base_low, base_high)
                high = low + random.randint(10 + poke2_mod['move'][0], 20 + poke2_mod['move'][1])
                poke2_moves.append(f"{fixed_emojis[i]} {m['name']}: {low}-{high} de daño")
                poke2_moves_ranges.append((low, high))

            poke1_hp = int(150 * poke1_mod['hp'])
            poke2_hp = int(150 * poke2_mod['hp'])
            max_user_hp = poke1_hp
            max_bot_hp = poke2_hp
            user_hp = poke1_hp
            bot_hp = poke2_hp
            max_turns = 5
            turn = 1

            def hp_bar(current, maxhp):
                blocks = 10
                filled = int((current / maxhp) * blocks)
                green = '🟩' * filled
                white = '⬜' * (blocks - filled)
                return f'{green}{white} {current}/{maxhp}'

            emojis = fixed_emojis[:len(poke1_moves)]
            used_moves = set()
            battle_msg = None

            while user_hp > 0 and bot_hp > 0 and turn <= max_turns:
                moves_text = '\n'.join([f"{name}" for name in poke1_moves])
                embed = discord.Embed(
                    title=f'¡Batalla Pokémon! ⚔️ (Turno {turn}/{max_turns})',
                    description=f"Entrenador: {ctx.author.mention}\n\nDaño estimado de tus ataques:\n{moves_text}",
                    color=discord.Color.gold()
                )
                embed.add_field(
                    name=f"{poke1_name} (Tú)",
                    value=f"Vida: {hp_bar(user_hp, max_user_hp)}\n\nAtaque: {poke1_atk}\nDefensa: {poke1_def}\nVelocidad: {poke1_speed}",
                    inline=True
                )
                embed.add_field(
                    name=f"{poke2_name} (Enemigo)",
                    value=f"Vida: {hp_bar(bot_hp, max_bot_hp)}\n\nAtaque: {poke2_atk}\nDefensa: {poke2_def}\nVelocidad: {poke2_speed}",
                    inline=True
                )
                embed.set_thumbnail(url=poke1_sprite)
                embed.set_image(url=poke2_sprite)
                embed.set_footer(text='¡Elige tu ataque reaccionando a un emoji!')
                if battle_msg is None:
                    battle_msg = await ctx.send(embed=embed)
                    for emoji in emojis:
                        await battle_msg.add_reaction(emoji)
                else:
                    await battle_msg.edit(embed=embed)
                def get_damage_range_from_text(text):
                    import re
                    match = re.search(r'(\d+)-(\d+)', text)
                    if match:
                        return int(match.group(1)), int(match.group(2))
                    return 10, 20
                def get_move_name_from_text(text):
                    return text.split(' ', 1)[1].split(':')[0]
                def check(reaction, user):
                    return user == ctx.author and str(reaction.emoji) in emojis and reaction.message.id == battle_msg.id and str(reaction.emoji) not in used_moves
                try:
                    reaction, user = await ctx.bot.wait_for('reaction_add', timeout=60.0, check=check)
                except asyncio.TimeoutError:
                    await ctx.send(f"⏰ {ctx.author.mention} se acabó el tiempo de espera. ¡La batalla terminó!")
                    return
                idx = emojis.index(str(reaction.emoji))
                move_text = poke1_moves[idx]
                move_name = get_move_name_from_text(move_text)
                low, high = get_damage_range_from_text(move_text)
                user_crit_chance = 0.15
                if poke2_data.get('legendario_x5', False):
                    user_crit_chance *= 10
                    if user_crit_chance > 1:
                        user_crit_chance = 1.0
                crit = random.random() < user_crit_chance
                dmg = random.randint(low-5, high+5)
                if crit:
                    dmg = int(dmg * 1.5)
                bot_hp = max(0, bot_hp - dmg)
                used_moves.add(str(reaction.emoji))
                bot_idx = random.randint(0, len(poke2_moves)-1)
                bot_move_text = poke2_moves[bot_idx]
                bot_move_name = get_move_name_from_text(bot_move_text)
                bot_low, bot_high = get_damage_range_from_text(bot_move_text)
                bot_crit = random.random() < 0.10
                bot_dmg = random.randint(bot_low-5, bot_high+5)
                if bot_crit:
                    bot_dmg = int(bot_dmg * 1.5)
                user_hp = max(0, user_hp - bot_dmg)
                moves_text = '\n'.join([f"{name}" for name in poke1_moves])
                embed = discord.Embed(
                    title=f'¡Batalla Pokémon! ⚔️ (Turno {turn}/{max_turns})',
                    description=f"Entrenador: {ctx.author.mention}\n\nDaño estimado de tus ataques:\n{moves_text}",
                    color=discord.Color.gold()
                )
                embed.add_field(
                    name=f"{poke1_name} (Tú)",
                    value=f"Vida: {hp_bar(user_hp, max_user_hp)}\n\nAtaque: {poke1_atk}\nDefensa: {poke1_def}\nVelocidad: {poke1_speed}",
                    inline=True
                )
                embed.add_field(
                    name=f"{poke2_name} (Enemigo)",
                    value=f"Vida: {hp_bar(bot_hp, max_bot_hp)}\n\nAtaque: {poke2_atk}\nDefensa: {poke2_def}\nVelocidad: {poke2_speed}",
                    inline=True
                )
                embed.set_thumbnail(url=poke1_sprite)
                embed.set_image(url=poke2_sprite)
                embed.set_footer(text='¡Elige tu ataque reaccionando a un emoji!')
                resultado = f"{poke1_name} usó **{move_name}** y causó **{dmg}** de daño."
                if crit:
                    resultado += " **¡Golpe crítico!**"
                resultado += f"\n{poke2_name} usó **{bot_move_name}** y causó **{bot_dmg}** de daño."
                if bot_crit:
                    resultado += " **¡Golpe crítico!**"
                embed.add_field(name='Resultado', value=resultado, inline=False)
                await battle_msg.edit(embed=embed)
                turn += 1
                await battle_msg.clear_reactions()
                if turn <= max_turns and user_hp > 0 and bot_hp > 0:
                    await asyncio.sleep(2)
                    for emoji in emojis:
                        if emoji not in used_moves:
                            await battle_msg.add_reaction(emoji)
            # Resultado final
            # Determinar resultado según vida restante
            if user_hp > bot_hp:
                desc = f"🎉 ¡Victoria! Tu {poke1_name} ⭐ venció a {poke2_name}!"
                color = discord.Color.green()
                emoji = "🎉"
            elif bot_hp > user_hp:
                desc = f"😢 Derrota. Tu {poke1_name} ⭐ perdió contra {poke2_name}..."
                color = discord.Color.red()
                emoji = "😢"
            else:
                desc = f"⚔️ ¡La batalla terminó en empate!"
                color = discord.Color.gold()
                emoji = "⚔️"
            mensaje_captura = "\n\n**✨ ¿Te gustaría capturar Pokémon? Usa el comando `!pbr` para intentar capturar y coleccionar Pokémon tras la batalla. ¡Atrápalos a todos! ✨**"
            embed = discord.Embed(
                title='Resultado final',
                description=f"{emoji} {desc}{mensaje_captura}",
                color=color
            )
            embed.add_field(name=f"{poke1_name} ⭐ (Tú)", value=f"Vida: {user_hp}/{max_user_hp}", inline=True)
            embed.add_field(name=f"{poke2_name} (Enemigo)", value=f"Vida: {bot_hp}/{max_bot_hp}", inline=True)
            embed.set_thumbnail(url=poke1_sprite)
            embed.set_image(url=poke2_sprite)
            await ctx.send(embed=embed)
    except Exception as e:
        await ctx.send(f'Ocurrió un error en la batalla Pokémon: {e}')

@bot.command()
async def mute(ctx, miembro: discord.Member, tiempo: str = None):
    perms = ctx.author.guild_permissions
    if not (perms.moderate_members or perms.administrator):
        if miembro is None:
            embed = discord.Embed(
                title="🔇 Uso del comando mute",
                description="**Silencia a un usuario durante X minutos.**\n\nUso: `!mute @usuario [minutos]`\nEjemplo: `!mute @usuario 5`",
                color=discord.Color.red()
            )
            embed.set_footer(text="Solo administradores pueden usar este comando.")
            await ctx.send(embed=embed)
        else:
            embed = discord.Embed(
                title="⛔ Permiso denegado",
                description="No puedes hacer esto. Te hacen falta permisos para silenciar usuarios.",
                color=discord.Color.dark_red()
            )
            await ctx.send(embed=embed)
        return
    if ctx.author.id == miembro.id:
        embed = discord.Embed(
            description="⛔ No puedes hacer esto.",
            color=discord.Color.dark_red()
        )
        await ctx.send(embed=embed)
        return
    from datetime import timedelta
    import re
    # Verificar jerarquía de roles (el bot puede sancionar, pero el usuario no debe poder sancionar a roles iguales o superiores)
    if miembro.top_role >= ctx.author.top_role:
        embed = discord.Embed(
            description=f"⛔ No puedes silenciar a {miembro.mention} porque tiene un rol igual o superior al tuyo.",
            color=discord.Color.dark_red()
        )
        await ctx.send(embed=embed)
        return
    # Verificar si el usuario es administrador
    if any(r.permissions.administrator for r in miembro.roles):
        embed = discord.Embed(
            description=f"⛔ No se puede silenciar a administradores como {miembro.mention}.",
            color=discord.Color.dark_red()
        )
        await ctx.send(embed=embed)
        return
    minutos = 10  # valor por defecto
    if tiempo:
        match = re.match(r"^(\d+)([mhd])$", tiempo.lower())
        if match:
            valor, sufijo = int(match.group(1)), match.group(2)
            if sufijo == 'm':
                minutos = valor
            elif sufijo == 'h':
                minutos = valor * 60
            elif sufijo == 'd':
                minutos = valor * 60 * 24
        else:
            # Si solo pasan un número, lo tomamos como minutos
            if tiempo.isdigit():
                minutos = int(tiempo)
    try:
        await miembro.timeout(timedelta(minutes=minutos), reason=f"Muteado por {minutos} minutos por {ctx.author}")
        embed = discord.Embed(
            description=f"🔇 {miembro.mention} ha sido silenciado (timeout) por {minutos} minutos.",
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)
    except Exception as e:
        embed = discord.Embed(
            description=f"⛔ No se pudo silenciar a {miembro.mention}. Error: {e}",
            color=discord.Color.dark_red()
        )
        await ctx.send(embed=embed)

@mute.error
async def mute_error(ctx, error):
    if isinstance(error, commands.MissingRequiredArgument):
        embed = discord.Embed(
            title="🔇 Uso del comando mute",
            description="**Silencia a un usuario durante X minutos.**\n\nUso: `!mute @usuario [minutos]`\nEjemplo: `!mute @usuario 5`",
            color=discord.Color.red()
        )
        embed.set_footer(text="Solo administradores pueden usar este comando.")
        await ctx.send(embed=embed)
    elif isinstance(error, commands.MissingPermissions):
        embed = discord.Embed(
            title="⛔ Permiso denegado",
            description="🚫 **Te hacen falta permisos para usar este comando.**\n\nSolo usuarios con permisos pueden usar este comando.",
            color=discord.Color.dark_red()
        )
        await ctx.send(embed=embed)
    else:
        await ctx.send(f"Ocurrió un error: {str(error)}")

@bot.command()
async def unmute(ctx, miembro: discord.Member):
    perms = ctx.author.guild_permissions
    if not (perms.moderate_members or perms.administrator):
        if miembro is None:
            embed = discord.Embed(
                title="🔊 Uso del comando unmute",
                description="**Desmutea a un usuario.**\n\nUso: `!unmute @usuario`\nEjemplo: `!unmute @usuario`",
                color=discord.Color.red()
            )
            embed.set_footer(text="Solo usuarios con permisos pueden usar este comando.")
            await ctx.send(embed=embed)
        else:
            embed = discord.Embed(
                title="⛔ Permiso denegado",
                description="No puedes hacer esto. Te hacen falta permisos para desilenciar usuarios.",
                color=discord.Color.dark_red()
            )
            await ctx.send(embed=embed)
        return
    if ctx.author.id == miembro.id:
        embed = discord.Embed(
            description="⛔ No puedes hacer esto.",
            color=discord.Color.dark_red()
        )
        await ctx.send(embed=embed)
        return
    from datetime import timedelta
    try:
        await miembro.timeout(timedelta(seconds=0), reason=f"Unmuteado por {ctx.author}")
        embed = discord.Embed(
            description=f"🔊 {miembro.mention} ha sido desmuteado (timeout removido).",
            color=discord.Color.green()
        )
        await ctx.send(embed=embed)
    except Exception as e:
        embed = discord.Embed(
            description=f"⛔ No se pudo desmutear a {miembro.mention}. Error: {e}",
            color=discord.Color.dark_red()
        )
        await ctx.send(embed=embed)

@unmute.error
async def unmute_error(ctx, error):
    if isinstance(error, commands.MissingRequiredArgument):
        embed = discord.Embed(
            title="🔊 Uso del comando unmute",
            description="**Desmutea a un usuario.**\n\nUso: `!unmute @usuario`\nEjemplo: `!unmute @usuario`",
            color=discord.Color.red()
        )
        embed.set_footer(text="Solo usuarios con permisos pueden usar este comando.")
        await ctx.send(embed=embed)
    elif isinstance(error, commands.MissingPermissions):
        embed = discord.Embed(
            title="⛔ Permiso denegado",
            description="🚫 **Te hacen falta permisos para usar este comando.**\n\nSolo usuarios con permisos pueden usar este comando.",
            color=discord.Color.dark_red()
        )
        await ctx.send(embed=embed)
    else:
        await ctx.send(f"Ocurrió un error: {str(error)}")

# Comando pbr: Batalla Pokémon con opción de captura
@bot.command()
async def pbr(ctx):
    import random, time
    import aiohttp

    fixed_emojis = ['<:pokebola:1466655628834639922>', '<:p1:1466657458540773552>', '<:p2:1466657477209882675>', '<:p3:1466657493277999337>', '<:p4:1466657512110555258>', '🙂']
    inventario = cargar_inventario()
    user_id = str(ctx.author.id)
    now = int(time.time())
    cooldown = 60  # 60 segundos (1 minuto)
    last_pbr = inventario.get(user_id, {}).get('last_pbr', 0)
    restante = cooldown - (now - last_pbr)
    if restante > 0:
        await ctx.send(f"⏳ Espera {restante} segundos antes de volver a usar el comando pbr.")
        return
    if user_id not in inventario:
        inventario[user_id] = {}
    inventario[user_id]['last_pbr'] = now
    guardar_inventario(inventario)
    try:
        loading_msg = await ctx.send('⚔️ ¡Batalla Pokémon! Cargando...')
        await asyncio.sleep(3)
        await loading_msg.delete()

        async with aiohttp.ClientSession() as session:
            async with session.get('https://pokeapi.co/api/v2/pokemon?limit=10000') as resp:
                if resp.status != 200:
                    await ctx.send('❌ Error al obtener la lista de Pokémon de la API.')
                    print('Error: No se pudo obtener la lista de Pokémon')
                    return
                data = await resp.json()
                all_pokemon = data['results']

            # await ctx.send('Depuración: datos de pokémon obtenidos')
            poke_cache = {}
            async def get_pokemon_data(url):
                if url in poke_cache:
                    return poke_cache[url]
                async with session.get(url) as resp:
                    poke_data = await resp.json()
                    poke_cache[url] = poke_data
                    return poke_data

            def get_rarity(poke_url):
                import re
                match = re.search(r'/pokemon/(\d+)/', poke_url)
                if not match:
                    return 'comun'
                poke_id = int(match.group(1))
                if poke_id <= 151:
                    return 'comun'
                elif poke_id <= 251:
                    return 'poco_comun'
                elif poke_id <= 386:
                    return 'raro'
                elif poke_id <= 649:
                    return 'muy_raro'
                else:
                    return 'legendario'
            def get_rarity_by_data(poke_url):
                return get_rarity(poke_url)
            rarity_weights = {
                'comun': 45,
                'poco_comun': 20,
                'raro': 15,
                'muy_raro': 10,
                'legendario': 7
            }
            weighted_pokemon = []
            for poke in all_pokemon:
                rarity = get_rarity(poke['url'])
                weighted_pokemon.extend([poke] * rarity_weights[rarity])

            # await ctx.send('Depuración: weighted_pokemon listo')
            # Elegir Pokémon jugador
            while True:
                import random as pyrand
                if pyrand.random() < 0.02:
                    legendarios = [poke for poke in weighted_pokemon if get_rarity_by_data(poke['url']) == 'legendario']
                    if legendarios:
                        poke1 = pyrand.choice(legendarios)
                        poke1_data = await get_pokemon_data(poke1['url'])
                        poke1_data['legendario_x5'] = True
                        if len(poke1_data['moves']) >= 1:
                            break
                poke1 = random.choice(weighted_pokemon)
                poke1_data = await get_pokemon_data(poke1['url'])
                poke1_data['legendario_x5'] = False
                if len(poke1_data['moves']) >= 1:
                    break
            # await ctx.send('Depuración: poke1 elegido')
            while True:
                if pyrand.random() < 0.02:
                    legendarios = [poke for poke in weighted_pokemon if get_rarity_by_data(poke['url']) == 'legendario']
                    if legendarios:
                        poke2 = pyrand.choice(legendarios)
                        poke2_data = await get_pokemon_data(poke2['url'])
                        poke2_data['legendario_x5'] = True
                        if len(poke2_data['moves']) >= 1:
                            break
                match_type_or_stats = pyrand.random() < 0.4
                if match_type_or_stats:
                    poke1_types = [t['type']['name'] for t in poke1_data['types']]
                    poke1_stats_sum = sum([s['base_stat'] for s in poke1_data['stats']])
                    candidates = []
                    for poke in weighted_pokemon:
                        poke2_data = await get_pokemon_data(poke['url'])
                        poke2_types = [t['type']['name'] for t in poke2_data['types']]
                        poke2_stats_sum = sum([s['base_stat'] for s in poke2_data['stats']])
                        type_match = any(t in poke1_types for t in poke2_types)
                        stats_match = abs(poke2_stats_sum - poke1_stats_sum) <= poke1_stats_sum * 0.1
                        if (type_match or stats_match) and len(poke2_data['moves']) >= 1:
                            poke2_data['legendario_x5'] = False
                            candidates.append((poke, poke2_data))
                    if candidates:
                        poke2, poke2_data = pyrand.choice(candidates)
                        break
                poke2 = random.choice(weighted_pokemon)
                poke2_data = await get_pokemon_data(poke2['url'])
                poke2_data['legendario_x5'] = False
                if len(poke2_data['moves']) >= 1:
                    break
            # await ctx.send('Depuración: poke2 elegido')
            # --- Secuencia de batalla igual que pbr ---
            poke1_rarity = get_rarity_by_data(poke1['url'])
            poke2_rarity = get_rarity_by_data(poke2['url'])
            poke1_sprite = poke1_data['sprites']['front_default']
            poke2_sprite = poke2_data['sprites']['front_default']
            poke1_name = poke1_data['name'].title()
            poke2_name = poke2_data['name'].title()
            poke1_atk = poke1_data['stats'][1]['base_stat']
            poke2_atk = poke2_data['stats'][1]['base_stat']
            poke1_def = poke1_data['stats'][2]['base_stat']
            poke2_def = poke2_data['stats'][2]['base_stat']
            poke1_speed = poke1_data['stats'][5]['base_stat']
            poke2_speed = poke2_data['stats'][5]['base_stat']
            if poke1_data.get('legendario_x5', False):
                poke1_atk *= 5
                poke1_def *= 5
                poke1_speed *= 5
            if poke2_data.get('legendario_x5', False):
                poke2_atk *= 5
                poke2_def *= 5
                poke2_speed *= 5
            rarity_order = ['comun', 'poco_comun', 'raro', 'muy_raro', 'legendario']
            rarity_mods = {
                'comun':       {'hp': 1.0, 'atk': 1.0, 'def': 1.0, 'spd': 1.0, 'move': (0, 0)},
                'poco_comun':  {'hp': 1.2, 'atk': 1.2, 'def': 1.2, 'spd': 1.2, 'move': (3, 3)},
                'raro':        {'hp': 1.5, 'atk': 1.5, 'def': 1.5, 'spd': 1.5, 'move': (6, 6)},
                'muy_raro':    {'hp': 1.8, 'atk': 1.8, 'def': 1.8, 'spd': 1.8, 'move': (10, 10)},
                'legendario':  {'hp': 2.2, 'atk': 2.2, 'def': 2.2, 'spd': 2.2, 'move': (16, 16)}
            }
            poke1_idx = rarity_order.index(poke1_rarity)
            poke2_idx = rarity_order.index(poke2_rarity)
            if poke1_idx > poke2_idx:
                poke1_mod = rarity_mods[poke1_rarity]
                poke2_mod = rarity_mods[poke2_rarity]
                poke1_mod = {k: v*0.8 for k, v in poke1_mod.items() if k != 'move'} | {'move': tuple(x-2 for x in poke1_mod['move'])}
                poke2_mod = {k: v*1.2 for k, v in poke2_mod.items() if k != 'move'} | {'move': tuple(x+2 for x in poke2_mod['move'])}
            elif poke2_idx > poke1_idx:
                poke1_mod = rarity_mods[poke1_rarity]
                poke2_mod = rarity_mods[poke2_rarity]
                poke1_mod = {k: v*1.2 for k, v in poke1_mod.items() if k != 'move'} | {'move': tuple(x+2 for x in poke1_mod['move'])}
                poke2_mod = {k: v*0.8 for k, v in poke2_mod.items() if k != 'move'} | {'move': tuple(x-2 for x in poke2_mod['move'])}
            else:
                poke1_mod = rarity_mods[poke1_rarity]
                poke2_mod = rarity_mods[poke2_rarity]

            async def get_move_info(move, session):
                url = move['move']['url']
                async with session.get(url) as resp:
                    move_data = await resp.json()
                    move_type = move_data['type']['name']
                    move_power = move_data['power'] if move_data['power'] is not None else 30
                    return {
                        'name': move['move']['name'].replace('-', ' ').title(),
                        'type': move_type,
                        'power': move_power
                    }
            poke1_moves_info = await asyncio.gather(*[get_move_info(m, session) for m in poke1_data['moves'][:5]])
            poke2_moves_info = await asyncio.gather(*[get_move_info(m, session) for m in poke2_data['moves'][:5]])
            poke1_moves = []
            poke1_moves_ranges = []
            for i, m in enumerate(poke1_moves_info):
                base_low = 18 + poke1_mod['move'][0]
                base_high = 28 + poke1_mod['move'][1]
                low = random.randint(base_low, base_high)
                high = low + random.randint(10 + poke1_mod['move'][0], 20 + poke1_mod['move'][1])
                poke1_moves.append(f"{fixed_emojis[i]} {m['name']}: {low}-{high} de daño")
                poke1_moves_ranges.append((low, high))
            poke2_moves = []
            poke2_moves_ranges = []
            for i, m in enumerate(poke2_moves_info):
                base_low = 18 + poke2_mod['move'][0]
                base_high = 28 + poke2_mod['move'][1]
                low = random.randint(base_low, base_high)
                high = low + random.randint(10 + poke2_mod['move'][0], 20 + poke2_mod['move'][1])
                poke2_moves.append(f"{fixed_emojis[i]} {m['name']}: {low}-{high} de daño")
                poke2_moves_ranges.append((low, high))

            poke1_hp = int(150 * poke1_mod['hp'])
            poke2_hp = int(150 * poke2_mod['hp'])
            max_user_hp = poke1_hp
            max_bot_hp = poke2_hp
            user_hp = poke1_hp
            bot_hp = poke2_hp
            max_turns = 5
            turn = 1

            def hp_bar(current, maxhp):
                blocks = 10
                filled = int((current / maxhp) * blocks)
                green = '🟩' * filled
                white = '⬜' * (blocks - filled)
                return f'{green}{white} {current}/{maxhp}'

            emojis = fixed_emojis[:len(poke1_moves)]
            used_moves = set()
            battle_msg = None

            while user_hp > 0 and bot_hp > 0 and turn <= max_turns:
                moves_text = '\n'.join([f"{name}" for name in poke1_moves])
                embed = discord.Embed(
                    title=f'¡Batalla Pokémon! ⚔️ (Turno {turn}/{max_turns})',
                    description=f"Entrenador: {ctx.author.mention}\n\nDaño estimado de tus ataques:\n{moves_text}",
                    color=discord.Color.gold()
                )
                embed.add_field(
                    name=f"{poke1_name} (Tú)",
                    value=f"Vida: {hp_bar(user_hp, max_user_hp)}\n\nAtaque: {poke1_atk}\nDefensa: {poke1_def}\nVelocidad: {poke1_speed}",
                    inline=True
                )
                embed.add_field(
                    name=f"{poke2_name} (Enemigo)",
                    value=f"Vida: {hp_bar(bot_hp, max_bot_hp)}\n\nAtaque: {poke2_atk}\nDefensa: {poke2_def}\nVelocidad: {poke2_speed}",
                    inline=True
                )
                embed.set_thumbnail(url=poke1_sprite)
                embed.set_image(url=poke2_sprite)
                embed.set_footer(text='¡Elige tu ataque reaccionando a un emoji!')
                if battle_msg is None:
                    battle_msg = await ctx.send(embed=embed)
                    for emoji in emojis:
                        await battle_msg.add_reaction(emoji)
                else:
                    await battle_msg.edit(embed=embed)
                def get_damage_range_from_text(text):
                    import re
                    match = re.search(r'(\d+)-(\d+)', text)
                    if match:
                        return int(match.group(1)), int(match.group(2))
                    return 10, 20
                def get_move_name_from_text(text):
                    return text.split(' ', 1)[1].split(':')[0]
                def check(reaction, user):
                    return user == ctx.author and str(reaction.emoji) in emojis and reaction.message.id == battle_msg.id and str(reaction.emoji) not in used_moves
                try:
                    reaction, user = await ctx.bot.wait_for('reaction_add', timeout=60.0, check=check)
                except asyncio.TimeoutError:
                    await ctx.send(f"⏰ {ctx.author.mention} se acabó el tiempo de espera. ¡La batalla terminó!")
                    return
                idx = emojis.index(str(reaction.emoji))
                move_text = poke1_moves[idx]
                move_name = get_move_name_from_text(move_text)
                low, high = get_damage_range_from_text(move_text)
                user_crit_chance = 0.15
                if poke2_data.get('legendario_x5', False):
                    user_crit_chance *= 10
                    if user_crit_chance > 1:
                        user_crit_chance = 1.0
                crit = random.random() < user_crit_chance
                dmg = random.randint(low-5, high+5)
                if crit:
                    dmg = int(dmg * 1.5)
                bot_hp = max(0, bot_hp - dmg)
                used_moves.add(str(reaction.emoji))
                bot_idx = random.randint(0, len(poke2_moves)-1)
                bot_move_text = poke2_moves[bot_idx]
                bot_move_name = get_move_name_from_text(bot_move_text)
                bot_low, bot_high = get_damage_range_from_text(bot_move_text)
                bot_crit = random.random() < 0.10
                bot_dmg = random.randint(bot_low-5, bot_high+5)
                if bot_crit:
                    bot_dmg = int(bot_dmg * 1.5)
                user_hp = max(0, user_hp - bot_dmg)
                moves_text = '\n'.join([f"{name}" for name in poke1_moves])
                embed = discord.Embed(
                    title=f'¡Batalla Pokémon! ⚔️ (Turno {turn}/{max_turns})',
                    description=f"Entrenador: {ctx.author.mention}\n\nDaño estimado de tus ataques:\n{moves_text}",
                    color=discord.Color.gold()
                )
                embed.add_field(
                    name=f"{poke1_name} (Tú)",
                    value=f"Vida: {hp_bar(user_hp, max_user_hp)}\n\nAtaque: {poke1_atk}\nDefensa: {poke1_def}\nVelocidad: {poke1_speed}",
                    inline=True
                )
                embed.add_field(
                    name=f"{poke2_name} (Enemigo)",
                    value=f"Vida: {hp_bar(bot_hp, max_bot_hp)}\n\nAtaque: {poke2_atk}\nDefensa: {poke2_def}\nVelocidad: {poke2_speed}",
                    inline=True
                )
                embed.set_thumbnail(url=poke1_sprite)
                embed.set_image(url=poke2_sprite)
                embed.set_footer(text='¡Elige tu ataque reaccionando a un emoji!')
                resultado = f"{poke1_name} usó **{move_name}** y causó **{dmg}** de daño."
                if crit:
                    resultado += " **¡Golpe crítico!**"
                resultado += f"\n{poke2_name} usó **{bot_move_name}** y causó **{bot_dmg}** de daño."
                if bot_crit:
                    resultado += " **¡Golpe crítico!**"
                embed.add_field(name='Resultado', value=resultado, inline=False)
                await battle_msg.edit(embed=embed)
                turn += 1
                await battle_msg.clear_reactions()
                if turn <= max_turns and user_hp > 0 and bot_hp > 0:
                    await asyncio.sleep(2)
                    for emoji in emojis:
                        if emoji not in used_moves:
                            await battle_msg.add_reaction(emoji)
            # Resultado final
            # Determinar resultado según vida restante
            if user_hp > bot_hp:
                desc = f"🎉 ¡Victoria! Tu {poke1_name} ⭐ venció a {poke2_name}!"
                color = discord.Color.green()
                emoji = "🎉"
            elif bot_hp > user_hp:
                desc = f"😢 Derrota. Tu {poke1_name} ⭐ perdió contra {poke2_name}..."
                color = discord.Color.red()
                emoji = "😢"
            else:
                desc = f"⚔️ ¡La batalla terminó en empate!"
                color = discord.Color.gold()
                emoji = "⚔️"
            embed = discord.Embed(
                title='Resultado final',
                description=f"{emoji} {desc}",
                color=color
            )
            embed.add_field(name=f"{poke1_name} ⭐ (Tú)", value=f"Vida: {user_hp}/{max_user_hp}", inline=True)
            embed.add_field(name=f"{poke2_name} (Enemigo)", value=f"Vida: {bot_hp}/{max_bot_hp}", inline=True)
            embed.set_thumbnail(url=poke1_sprite)
            embed.set_image(url=poke2_sprite)
            await ctx.send(embed=embed)

            # Solo permitir captura y recompensa si el usuario gana
            if user_hp > bot_hp:
                # Recompensa por victoria
                recompensa_monedas = random.randint(50, 75)
                user_id = str(ctx.author.id)
                inventario = cargar_inventario()
                if user_id not in inventario:
                    inventario[user_id] = {}
                if "monedas" not in inventario[user_id]:
                    inventario[user_id]["monedas"] = 0
                inventario[user_id]["monedas"] += recompensa_monedas
                # Registrar victoria en ranking
                if "pbr_ganadas" not in inventario[user_id]:
                    inventario[user_id]["pbr_ganadas"] = 0
                inventario[user_id]["pbr_ganadas"] += 1
                # Probabilidad de ganar una pokebola normal (30%)
                gano_pokebola = random.random() < 0.3
                if "pokebolas" not in inventario[user_id]:
                    inventario[user_id]["pokebolas"] = 0
                mensaje_extra = ""
                if gano_pokebola:
                    inventario[user_id]["pokebolas"] += 1
                    mensaje_extra = f' y una <:pokeball:1467336778150314105> Pokébola'
                guardar_inventario(inventario)
                await ctx.send(f'💰 {ctx.author.mention} ¡Has ganado {recompensa_monedas} monedas por tu victoria{mensaje_extra}!')
                # --- CAPTURA ---
                class BolaView(View):
                    def __init__(self, autor, inventario, ctx):
                        super().__init__(timeout=60)
                        self.value = None
                        self.autor = autor
                        self.selected_ball = None
                        self.inventario = inventario
                        self.ctx = ctx
                        self.balls = [
                            {"key": "pokebolas", "label": "Pokébola", "emoji": discord.PartialEmoji(name="pokebola", id=1466655628834639922), "prob": 0.5},
                            {"key": "super_ball", "label": "Super Ball", "emoji": discord.PartialEmoji(name="p1", id=1466657458540773552), "prob": 0.7},
                            {"key": "ultra_ball", "label": "Ultra Ball", "emoji": discord.PartialEmoji(name="p2", id=1466657477209882675), "prob": 0.9},
                            {"key": "master_ball", "label": "Master Ball", "emoji": discord.PartialEmoji(name="p3", id=1466657493277999337), "prob": 1.0},
                            {"key": "evo_ball", "label": "Evo Ball", "emoji": discord.PartialEmoji(name="p4", id=1466657512110555258), "prob": 0.3}
                        ]
                        # Agregar Mega Evo a la lista de bolas si el usuario tiene
                        if self.inventario.get("mega_evo", 0) > 0:
                            self.balls.append({"key": "mega_evo", "label": "Mega Evo", "emoji": discord.PartialEmoji(name="megaevo", id=1467951770369261711), "prob": 0.2})
                        emoji_dict = {
                            "pokebolas": discord.PartialEmoji(name="pokebola", id=1466655628834639922),
                            "super_ball": discord.PartialEmoji(name="p1", id=1466657458540773552),
                            "ultra_ball": discord.PartialEmoji(name="p2", id=1466657477209882675),
                            "master_ball": discord.PartialEmoji(name="p3", id=1466657493277999337),
                            "evo_ball": discord.PartialEmoji(name="p4", id=1466657512110555258),
                            "mega_evo": discord.PartialEmoji(name="megaevo", id=1467951770369261711)
                        }
                        for ball in self.balls:
                            if self.inventario.get(ball["key"], 0) > 0:
                                btn = Button(label=ball['label'], style=discord.ButtonStyle.primary, custom_id=ball["key"], emoji=ball["emoji"])
                                btn.callback = self.make_callback(ball["key"])
                                self.add_item(btn)

                    def make_callback(self, key):
                        async def callback(interaction):
                            if interaction.user != self.autor:
                                await interaction.response.send_message('Solo el autor puede elegir.', ephemeral=True)
                                return
                            self.selected_ball = key
                            self.value = True
                            self.stop()
                        return callback

                    async def interaction_check(self, interaction: discord.Interaction):
                        return interaction.user == self.autor

                    async def on_timeout(self):
                        try:
                            await self.msg.edit(view=None)
                            await self.ctx.send('⏰ ¡El Pokémon ha escapado por falta de respuesta!')
                        except Exception:
                            pass
                class CapturaView(View):
                    def __init__(self, autor):
                        super().__init__(timeout=60)
                        self.value = None
                        self.autor = autor
                    async def on_timeout(self):
                        try:
                            await self.msg.edit(view=None)
                            await self.ctx.send('⏰ ¡El Pokémon ha escapado por falta de respuesta!')
                        except Exception:
                            pass
                    @discord.ui.button(label='Sí', style=discord.ButtonStyle.success)
                    async def si(self, interaction: discord.Interaction, button: Button):
                        if interaction.user != self.autor:
                            await interaction.response.send_message('Solo el autor puede elegir.', ephemeral=True)
                            return
                        await interaction.response.defer()
                        self.value = True
                        self.stop()
                    @discord.ui.button(label='No', style=discord.ButtonStyle.danger)
                    async def no_button(self, interaction: discord.Interaction, button: Button):
                        if interaction.user != self.autor:
                            await interaction.response.send_message('Solo el autor puede elegir.', ephemeral=True)
                            return
                        await interaction.response.defer()
                        self.value = False
                        self.stop()

                view = CapturaView(ctx.author)
                view.ctx = ctx
                embed_captura = discord.Embed(
                    title=f'{ctx.author.display_name} ¿quieres capturar a {poke2_name}?',
                    description=f'{ctx.author.mention} Usarás 1 pokébola si eliges capturar.',
                    color=discord.Color.purple()
                )
                embed_captura.set_image(url=poke2_sprite)
                msg = await ctx.send(embed=embed_captura, view=view)
                view.msg = msg
                await view.wait()
                user_id = str(ctx.author.id)
                inventario = cargar_inventario()
                # Si el usuario no tiene pokébolas, mostrar error y NO quitar los botones
                if inventario.get(user_id, {"pokebolas": 0})["pokebolas"] < 1:
                    await ctx.send('❌ No tienes pokébolas en tu inventario. Usa el comando !drop para conseguir más.')
                    # No se quita el view, el usuario puede volver a intentar tras conseguir pokébolas
                    return
                # Si el usuario no responde en 60 segundos, el mensaje se maneja solo en on_timeout
                if view.value is None:
                    return
                if not view.value:
                    await msg.edit(view=None)
                    await ctx.send(embed=discord.Embed(title=f'😢 {poke2_name} escapó', description='¡El Pokémon ha escapado! Intenta en otra batalla.', color=discord.Color.red()).set_image(url=poke2_sprite))
                    return
                # --- Selección de bola ---
                inventario = cargar_inventario()
                user_balls = inventario.get(user_id, {})
                bola_view = BolaView(ctx.author, user_balls, ctx)
                bola_embed = discord.Embed(
                    title=f'{ctx.author.display_name} selecciona una Pokébola',
                    description=f'{ctx.author.mention} Elige el tipo de pokébola que quieres usar para intentar la captura.',
                    color=discord.Color.purple()
                )
                bola_embed.set_image(url=poke2_sprite)
                bola_msg = await ctx.send(embed=bola_embed, view=bola_view)
                bola_view.msg = bola_msg
                await bola_view.wait()
                if bola_view.selected_ball is None:
                    return
                selected_ball = bola_view.selected_ball
                intentos = 0
                max_intentos = 3
                capturado = False
                # Probabilidad basada en la wiki de Pokémon
                rareza_base = {
                    'comun': 0.5,
                    'poco_comun': 0.3,
                    'raro': 0.15,
                    'muy_raro': 0.07,
                    'legendario': 0.03
                }
                bola_mult = {
                    'pokebolas': 1.0,
                    'super_ball': 1.5,
                    'ultra_ball': 2.0,
                    'master_ball': 100.0,
                    'evo_ball': 1.2
                }
                poke2_rarity = get_rarity_by_data(poke2['url'])
                while intentos < max_intentos and not capturado:
                    inventario = cargar_inventario()
                    user_balls = inventario.get(user_id, {})
                    if user_balls.get(selected_ball, 0) < 1:
                        await ctx.send(embed=discord.Embed(title='❌ ¡Te has quedado sin pokébolas!', description='No puedes intentar capturar a este Pokémon. Usa el comando !drop para conseguir más.', color=discord.Color.red()))
                        break
                    inventario[user_id][selected_ball] -= 1
                    guardar_inventario(inventario)
                    base = rareza_base.get(poke2_rarity, 0.05)
                    mult = bola_mult.get(selected_ball, 1.0)
                    prob = min(1.0, base * mult)
                    if selected_ball == 'master_ball':
                        prob = 1.0
                    # --- Lógica especial Mega Evo ---
                    if selected_ball == 'mega_evo':
                        # Buscar si el Pokémon tiene megaevolución
                        async with aiohttp.ClientSession() as session:
                            async with session.get(f'https://pokeapi.co/api/v2/pokemon-species/{poke2_name.lower()}') as resp:
                                if resp.status == 200:
                                    species_data = await resp.json()
                                    mega_variety = None
                                    for variety in species_data.get('varieties', []):
                                        if 'mega' in variety['pokemon']['name']:
                                            mega_variety = variety['pokemon']['name']
                                            break
                                    if mega_variety:
                                        # 100% de captura y se gasta la Mega Evo
                                        inventario = cargar_inventario()
                                        if user_balls.get('mega_evo', 0) < 1:
                                            await ctx.send('❌ No tienes Mega Evo en tu inventario.')
                                            break
                                        inventario[user_id]['mega_evo'] -= 1
                                        guardar_inventario(inventario)
                                        # Obtener sprite y tipo de la megaevolución
                                        async with session.get(f'https://pokeapi.co/api/v2/pokemon/{mega_variety}') as mega_resp:
                                            if mega_resp.status == 200:
                                                mega_data = await mega_resp.json()
                                                mega_sprite = mega_data['sprites']['front_default']
                                                tipo_mega = None
                                                if "types" in mega_data and mega_data["types"]:
                                                    tipo_mega = mega_data["types"][0]["type"]["name"]
                                                if "pokemones" not in inventario[user_id]:
                                                    inventario[user_id]["pokemones"] = []
                                                inventario[user_id]["pokemones"].append({
                                                    "nombre": mega_variety.title(),
                                                    "sprite": mega_sprite,
                                                    "tipo": tipo_mega
                                                })
                                                guardar_inventario(inventario)
                                                await ctx.send(f'🎉 ¡Felicidades {ctx.author.mention}! Has capturado a {mega_variety.title()} (Mega Evolución) usando la Mega Evo!',
                                                    embed=discord.Embed(title=f'Pokémon megaevolucionado: {mega_variety.title()}', color=discord.Color.green()).set_image(url=mega_sprite))
                                                capturado = True
                                                break
                                    else:
                                        await ctx.send(f'😢 {ctx.author.mention} Este Pokémon no tiene megaevolución. La Mega Evo no se gastó y no se capturó nada.')
                                        break
                        break
                    # --- Lógica especial Evo Ball ---
                    if selected_ball == 'evo_ball':
                        # Obtener datos de evolución
                        evo_url = poke2.get('url')
                        evo_name = poke2_name
                        puede_evolucionar = False
                        evo_sprite = poke2_sprite
                        evo_poke_data = None
                        import re
                        def limpia_nombre(nombre):
                            # Elimina emojis, espacios y símbolos
                            return re.sub(r'<.*?>|[^a-zA-Z0-9\-]', '', nombre).lower()

                        def normaliza_nombre(nombre):
                            return nombre.lower().replace('-', '').replace('.', '').replace(' ', '')

                        async def buscar_evolucion(chain, nombre_base):
                            nombre_chain = normaliza_nombre(chain['species']['name'])
                            nombre_base_norm = normaliza_nombre(nombre_base)
                            if nombre_chain == nombre_base_norm:
                                if chain['evolves_to']:
                                    return chain['evolves_to'][0]['species']['name']
                                else:
                                    return None
                            for evo in chain.get('evolves_to', []):
                                res = await buscar_evolucion(evo, nombre_base)
                                if res:
                                    return res
                            return None

                        # Limpiar nombre para la búsqueda
                        nombre_limpio = limpia_nombre(poke2_name)
                        nombre_species = nombre_limpio.split('-')[0]
                        async with aiohttp.ClientSession() as session:
                            async with session.get(f'https://pokeapi.co/api/v2/pokemon-species/{nombre_species}') as resp:
                                if resp.status == 200:
                                    species_data = await resp.json()
                                    if species_data['evolution_chain']:
                                        evo_chain_url = species_data['evolution_chain']['url']
                                        async with session.get(evo_chain_url) as evo_resp:
                                            if evo_resp.status == 200:
                                                evo_chain = await evo_resp.json()
                                                chain = evo_chain['chain']
                                                evo_name_raw = await buscar_evolucion(chain, nombre_species)
                                                if evo_name_raw:
                                                    evo_name = evo_name_raw.title()
                                                    puede_evolucionar = True
                                                    # Obtener sprite de la evolución
                                                    async with session.get(f'https://pokeapi.co/api/v2/pokemon/{evo_name_raw}') as evo_poke_resp:
                                                        if evo_poke_resp.status == 200:
                                                            evo_poke_data = await evo_poke_resp.json()
                                                            evo_sprite = evo_poke_data['sprites']['front_default']
                        # Probabilidad de captura para Evo Ball (por ejemplo, 60%)
                        evo_ball_prob = 0.6
                        if puede_evolucionar:
                            if random.random() < evo_ball_prob:
                                if "pokemones" not in inventario[user_id]:
                                    inventario[user_id]["pokemones"] = []
                                # Verificar si ya tiene la evolución
                                ya_tiene_evo = any(p['nombre'].lower() == evo_name.lower() for p in inventario[user_id]["pokemones"])
                                if ya_tiene_evo:
                                    # Recompensa en monedas según rareza
                                    rareza_base = {
                                        'comun': 50,
                                        'poco_comun': 100,
                                        'raro': 200,
                                        'muy_raro': 400,
                                        'legendario': 1000
                                    }
                                    poke2_rarity = get_rarity_by_data(poke2['url'])
                                    recompensa = rareza_base.get(poke2_rarity, 50)
                                    inventario[user_id]["monedas"] = inventario[user_id].get("monedas", 0) + recompensa
                                    guardar_inventario(inventario)
                                    await ctx.send(f'💰 {ctx.author.mention} Ya tienes a {evo_name}, recibes {recompensa} monedas en su lugar.')
                                    break
                                tipo_evo = None
                                if evo_poke_data and "types" in evo_poke_data and evo_poke_data["types"]:
                                    tipo_evo = evo_poke_data["types"][0]["type"]["name"]
                                inventario[user_id]["pokemones"].append({
                                    "nombre": evo_name,
                                    "sprite": evo_sprite,
                                    "tipo": tipo_evo
                                })
                                guardar_inventario(inventario)
                                await ctx.send(f'🎉 ¡Felicidades {ctx.author.mention}! Has capturado a {evo_name} (¡Evolucionado con Evo Ball)!',
                                    embed=discord.Embed(title=f'Pokémon evolucionado: {evo_name}', color=discord.Color.green()).set_image(url=evo_sprite))
                                break
                            else:
                                await ctx.send(f'😢 {ctx.author.mention} La Evo Ball falló al intentar capturar y evolucionar a {evo_name}.')
                                break
                        else:
                            # Recompensa en monedas según rareza
                            rareza_base = {
                                'comun': 50,
                                'poco_comun': 100,
                                'raro': 200,
                                'muy_raro': 400,
                                'legendario': 1000
                            }
                            poke2_rarity = get_rarity_by_data(poke2['url'])
                            recompensa = rareza_base.get(poke2_rarity, 50)
                            inventario[user_id]["monedas"] = inventario[user_id].get("monedas", 0) + recompensa
                            guardar_inventario(inventario)
                            await ctx.send(f'💰 {ctx.author.mention} Usaste una Evo Ball en un Pokémon sin evolución. Recibes {recompensa} monedas en su lugar.')
                            break
                    # --- Fin lógica especial Evo Ball ---
                    capturado = random.random() < prob
                    if capturado:
                        if "pokemones" not in inventario[user_id]:
                            inventario[user_id]["pokemones"] = []
                        ya_tiene = any(p['nombre'].lower() == poke2_name.lower() for p in inventario[user_id]["pokemones"])
                        if ya_tiene:
                            # Recompensa en monedas según rareza
                            rareza_base = {
                                'comun': 50,
                                'poco_comun': 100,
                                'raro': 200,
                                'muy_raro': 400,
                                'legendario': 1000
                            }
                            poke2_rarity = get_rarity_by_data(poke2['url'])
                            recompensa = rareza_base.get(poke2_rarity, 50)
                            inventario[user_id]["monedas"] = inventario[user_id].get("monedas", 0) + recompensa
                            guardar_inventario(inventario)
                            await ctx.send(f'💰 {ctx.author.mention} Ya tienes a {poke2_name}, recibes {recompensa} monedas en su lugar.')
                        else:
                            tipo_principal = None
                            if "types" in poke2_data and poke2_data["types"]:
                                tipo_principal = poke2_data["types"][0]["type"]["name"]
                            # Guardar el Pokémon capturado SIN nivel inicial
                            inventario[user_id]["pokemones"].append({
                                "nombre": poke2_name,
                                "sprite": poke2_sprite,
                                "tipo": tipo_principal
                                # No se agrega campo 'nivel'
                            })
                            guardar_inventario(inventario)
                            await ctx.send(f'🎉 ¡Felicidades {ctx.author.mention}! Has capturado a {poke2_name}!'
                                ,embed=discord.Embed(title=f'Pokémon capturado: {poke2_name}', color=discord.Color.green()).set_image(url=poke2_sprite))
                        break
                    intentos += 1
                    if intentos >= max_intentos:
                        await ctx.send(embed=discord.Embed(title=f'😢 {poke2_name} escapó', description='¡El Pokémon ha escapado! Intenta en otra batalla.', color=discord.Color.red()).set_image(url=poke2_sprite))
                        break
                    # Preguntar si quiere intentar de nuevo
                    class ReintentarView(View):
                        def __init__(self, autor):
                            super().__init__(timeout=60)
                            self.value = None
                            self.autor = autor
                        async def on_timeout(self):
                            try:
                                await self.msg.edit(view=None)
                                await self.ctx.send('⏰ ¡El Pokémon ha escapado por falta de respuesta!')
                            except Exception:
                                pass
                        @discord.ui.button(label='Sí', style=discord.ButtonStyle.success)
                        async def si(self, interaction: discord.Interaction, button: Button):
                            if interaction.user != self.autor:
                                await interaction.response.send_message('Solo el autor puede elegir.', ephemeral=True)
                                return
                            await interaction.response.defer()
                            self.value = True
                            self.stop()
                        @discord.ui.button(label='No', style=discord.ButtonStyle.danger)
                        async def no_button(self, interaction: discord.Interaction, button: Button):
                            if interaction.user != self.autor:
                                await interaction.response.send_message('Solo el autor puede elegir.', ephemeral=True)
                                return
                            await interaction.response.defer()
                            self.value = False
                            self.stop()
                    view_retry = ReintentarView(ctx.author)
                    view_retry.ctx = ctx
                    embed_retry = discord.Embed(
                        title=f'{ctx.author.display_name} no lograste capturar a {poke2_name}',
                        description=f'{ctx.author.mention} ¿Quieres intentarlo de nuevo? (Se gastará otra pokébola)',
                        color=discord.Color.orange()
                    )
                    embed_retry.set_image(url=poke2_sprite)
                    msg_retry = await ctx.send(embed=embed_retry, view=view_retry)
                    view_retry.msg = msg_retry
                    await view_retry.wait()
                    if view_retry.value is None:
                        break
                    await msg_retry.edit(view=None)
                    if not view_retry.value:
                        await msg_retry.edit(view=None)
                        await ctx.send(embed=discord.Embed(title=f'😢 {poke2_name} escapó', description='¡El Pokémon ha escapado! Intenta en otra batalla.', color=discord.Color.red()).set_image(url=poke2_sprite))
                        break
                    # Si el usuario decide reintentar, volver a mostrar la selección de bola
                    inventario = cargar_inventario()
                    user_balls = inventario.get(user_id, {})
                    bola_view = BolaView(ctx.author, user_balls, ctx)
                    bola_embed = discord.Embed(
                        title=f'Selecciona una Pokébola',
                        description='Elige el tipo de pokébola que quieres usar para intentar la captura.',
                        color=discord.Color.purple()
                    )
                    bola_embed.set_image(url=poke2_sprite)
                    bola_msg = await ctx.send(embed=bola_embed, view=bola_view)
                    bola_view.msg = bola_msg
                    await bola_view.wait()
                    if bola_view.selected_ball is None:
                        break
                    selected_ball = bola_view.selected_ball
    except Exception as e:
        await ctx.send(f'❌ Error inesperado en la batalla: {e}')
        print(f'Error en pbr: {e}')


emoji_moneda = '<:moneda:1466656061783281738>'
emoji_pokebola = '<:pokeball:1467336778150314105>'


@bot.command()
@commands.cooldown(1, 60*20, BucketType.user)
async def drop(ctx):
    import random, time
    user_id = str(ctx.author.id)
    inventario = cargar_inventario()
    now = int(time.time())
    cooldown = 60*20  # 20 minutos
    # Inicializar claves necesarias si no existen
    if user_id not in inventario:
        inventario[user_id] = {}
    for clave in ["pokebolas", "monedas", "evo_ball"]:
        if clave not in inventario[user_id]:
            inventario[user_id][clave] = 0
    last_drop = inventario[user_id].get('last_drop', 0)
    restante = cooldown - (now - last_drop)
    if restante > 0:
        horas = int(restante // 3600)
        minutos = int((restante % 3600) // 60)
        await ctx.send(f"⏳ Ya reclamaste tu drop. Intenta de nuevo en {horas}h {minutos}m.")
        return
    # ...recompensas...
    pokebola_ganada = random.random() < 0.95
    pokebolas = random.randint(2, 4) if pokebola_ganada else 0
    evo_ball_ganada = random.random() < 0.07
    evo_balls = 1 if evo_ball_ganada else 0
    monedas = random.randint(50, 200)
    inventario[user_id]["pokebolas"] += pokebolas
    inventario[user_id]["evo_ball"] += evo_balls
    inventario[user_id]["monedas"] += monedas
    inventario[user_id]["last_drop"] = now
    guardar_inventario(inventario)
    desc = f"Has recibido: \n"
    if pokebolas:
        desc += f"- <:pokeball:1467336778150314105> {pokebolas} Pokébola(s)\n"
    else:
        desc += "- No recibiste pokébolas esta vez\n"
    if evo_balls:
        desc += f"- <:p4:1466657512110555258> {evo_balls} Evo Ball\n"
    desc += f"- <:moneda:1466656061783281738> {monedas} monedas Pokémon"
    embed = discord.Embed(title="🎁 ¡Drop diario!", description=desc, color=discord.Color.gold())
    await ctx.send(embed=embed)

@drop.error
async def drop_error(ctx, error):
    if isinstance(error, commands.CommandOnCooldown):
        await ctx.send(f"⏳ Ya reclamaste tu drop. Intenta de nuevo en {int(error.retry_after//3600)}h {(int(error.retry_after%3600)//60)}m.")
    else:
        await ctx.send(f"Ocurrió un error: {str(error)}")

# Nuevo comando: superdrop
@bot.command()
@commands.cooldown(1, 60*60*2, BucketType.user)
async def superdrop(ctx):
    import random, time
    user_id = str(ctx.author.id)
    inventario = cargar_inventario()
    now = int(time.time())
    cooldown = 60*60*2  # 2 horas
    # Inicializar claves necesarias si no existen
    if user_id not in inventario:
        inventario[user_id] = {}
    for clave in ["pokebolas", "super_ball", "ultra_ball", "master_ball", "evo_ball", "monedas"]:
        if clave not in inventario[user_id]:
            inventario[user_id][clave] = 0
    last_superdrop = inventario[user_id].get('last_superdrop', 0)
    restante = cooldown - (now - last_superdrop)
    if restante > 0:
        horas = int(restante // 3600)
        minutos = int((restante % 3600) // 60)
        await ctx.send(f"⏳ Ya reclamaste tu superdrop. Intenta de nuevo en {horas}h {minutos}m.")
        return
    pokebola_types = [
        {"nombre": "Pokébola", "emoji": "<:pokeball:1467336778150314105>", "prob": 0.85, "min": 2, "max": 4, "key": "pokebolas"},
        {"nombre": "Super Ball", "emoji": "<:p2:1466657477209882675>", "prob": 0.45, "min": 1, "max": 2, "key": "super_ball"},
        {"nombre": "Ultra Ball", "emoji": "<:p3:1466657493277999337>", "prob": 0.25, "min": 1, "max": 1, "key": "ultra_ball"},
        {"nombre": "Master Ball", "emoji": "<:p4:1466657512110555258>", "prob": 0.12, "min": 1, "max": 1, "key": "master_ball"},
        {"nombre": "Evo Ball", "emoji": "<:p4:1466657512110555258>", "prob": 0.15, "min": 1, "max": 1, "key": "evo_ball"}
    ]
    pokebolas_obtenidas = []
    for ball in pokebola_types:
        if random.random() < ball["prob"]:
            cantidad = random.randint(ball["min"], ball["max"])
            pokebolas_obtenidas.append((ball["nombre"], ball["emoji"], cantidad))
            inventario[user_id][ball["key"]] += cantidad
    monedas = random.randint(200, 500)
    inventario[user_id]["monedas"] += monedas
    inventario[user_id]["last_superdrop"] = now
    guardar_inventario(inventario)
    desc = f"¡Super Drop! Has recibido:\n"
    if pokebolas_obtenidas:
        for nombre, emoji, cantidad in pokebolas_obtenidas:
            desc += f"- {emoji} {cantidad} {nombre}\n"
    else:
        desc += "- No recibiste pokébolas raras esta vez\n"
    desc += f"- <:moneda:1466656061783281738> {monedas} monedas Pokémon"
    embed = discord.Embed(title="🌟 ¡Super Drop diario!", description=desc, color=discord.Color.purple())
    await ctx.send(embed=embed)

@superdrop.error
async def superdrop_error(ctx, error):
    if isinstance(error, commands.CommandOnCooldown):
        await ctx.send(f"⏳ Ya reclamaste tu superdrop. Intenta de nuevo en {int(error.retry_after//3600)}h {(int(error.retry_after%3600)//60)}m.")
    else:
        await ctx.send(f"Ocurrió un error: {str(error)}")

# Comando menu para ver inventario
@bot.command()
async def menu(ctx, usuario: discord.Member = None):
    # Diccionario de emojis por tipo
    tipo_emojis = {
        "water": "<:agua:1467424888506810604>",
        "fairy": "<:hada:1467424927073439960>",
        "poison": "<:veneno:1467424953807802491>",
        "grass": "<:planta:1467424969578250271>",
        "normal": "<:comun:1467424982815608945>",
        "dragon": "<:dragon:1467424995826466817>",
        "ice": "<:hielo:1467425008757510156>",
        "rock": "<:roca:1467425024783679619>",
        "ground": "<:tierra:1467425152986910791>",
        "fire": "<:fuego:1467425039807807540>",
        "steel": "<:acero:1467425060061970482>",
        "dark": "<:siniestro:1467425074960269427>",
        "psychic": "<:psiquico:1467425090718273707>",
        "ghost": "<:fantasma:1467425105058467841>",
        "flying": "<:volador:1467425119684005953>",
        "bug": "<:insecto:1467425173450788936>",
        "electric": "<:electrico:1467425212436840472>",
        "fighting": "🥊"  # No proporcionado, se mantiene emoji por defecto
    }
    # Si hay más de una mención, no mostrar nada
    if len(ctx.message.mentions) > 1:
        await ctx.send('❌ Solo puedes ver el inventario de un usuario a la vez.')
        return
    # Si se menciona a alguien, mostrar su inventario
    if usuario:
        user_id = str(usuario.id)
        nombre = usuario.display_name
    else:
        user_id = str(ctx.author.id)
        nombre = ctx.author.display_name
    inventario = cargar_inventario()
    items = inventario.get(user_id, {
        "pokebolas": 0,
        "super_ball": 0,
        "ultra_ball": 0,
        "master_ball": 0,
        "evo_ball": 0,
        "monedas": 0,
        "pokemones": []
    })
    emoji_pokebola = '<:pokeball:1467336778150314105>'
    emoji_moneda = '<:moneda:1466656061783281738>'
    emoji_p1 = '<:superball:1467336845875744879>'
    emoji_p2 = '<:ultraball:1467336881287991593>'
    emoji_p3 = '<:masterball:1467336678690787472>'
    emoji_p4 = '<:evoball:1467336811654418442>'
    embed = discord.Embed(title=f"🎒 Inventario de {nombre}", color=discord.Color.blue())
    pokebolas_text = (
        f"{emoji_pokebola} Pokébolas: **{items.get('pokebolas', 0)}**\n"
        f"{emoji_p1} Super Ball: **{items.get('super_ball', 0)}**\n"
        f"{emoji_p2} Ultra Ball: **{items.get('ultra_ball', 0)}**\n"
        f"{emoji_p3} Master Ball: **{items.get('master_ball', 0)}**\n"
        f"{emoji_p4} Evo Ball: **{items.get('evo_ball', 0)}**"
    )
    embed.add_field(name="Pokébolas", value=pokebolas_text, inline=False)
    embed.add_field(name=f"{emoji_moneda} Monedas Pokémon", value=f"{emoji_moneda} **{items.get('monedas', 0)}**", inline=False)
    pokes = items.get("pokemones", [])
    if pokes:
        pokes_sorted = sorted(pokes, key=lambda x: x['nombre'])
        poke_list = ''
        for poke in pokes_sorted:
            tipo = poke.get('tipo')
            emoji_tipo = tipo_emojis.get(tipo, '❓') if tipo else '<:pokeball:1467336778150314105>'
            nivel = poke.get('nivel')
            nombre = poke['nombre']
            # Limpiar cualquier emoji de tipo al inicio del nombre
            for em in tipo_emojis.values():
                if nombre.startswith(em):
                    nombre = nombre[len(em):].strip()
            if nivel:
                poke_list += f"{emoji_tipo} {nombre} (Nv. {nivel})\n"
            else:
                poke_list += f"{emoji_tipo} {nombre}\n"
        embed.add_field(name=f"🐾 Pokémon capturados", value=poke_list, inline=False)
    else:
        embed.add_field(name=f"🐾 Pokémon capturados", value="No tienes Pokémon capturados aún.", inline=False)
    embed.set_footer(text="¡Sigue jugando para conseguir más Pokémon y recompensas!")
    await ctx.send(embed=embed)

@bot.command(name="kick")
async def kick(ctx, miembro: discord.Member = None, *, razon: str = "No especificada"):
    perms = ctx.author.guild_permissions
    if not (perms.kick_members or perms.administrator):
        if miembro is None:
            embed = discord.Embed(
                title="👢 Uso del comando kick",
                description="**Expulsa a un usuario del servidor.**\n\nUso: `!kick @usuario [razón]`\nEjemplo: `!kick @Pepe spam`",
                color=discord.Color.red()
            )
            embed.set_footer(text="Solo administradores o moderadores pueden usar este comando.")
            await ctx.send(embed=embed)
        else:
            embed = discord.Embed(
                title="⛔ Permiso denegado",
                description="No puedes hacer esto. Te hacen falta permisos para expulsar usuarios.",
                color=discord.Color.dark_red()
            )
            await ctx.send(embed=embed)
        return
    if miembro is None:
        embed = discord.Embed(
            title="👢 Uso del comando kick",
            description="**Expulsa a un usuario del servidor.**\n\nUso: `!kick @usuario [razón]`\nEjemplo: `!kick @Pepe spam`",
            color=discord.Color.red()
        )
        embed.set_footer(text="Solo administradores o moderadores pueden usar este comando.")
        await ctx.send(embed=embed)
        return
    if ctx.author.id == miembro.id:
        embed = discord.Embed(
            description="⛔ No puedes expulsarte a ti mismo.",
            color=discord.Color.dark_red()
        )
        await ctx.send(embed=embed)
        return
    # Verificar jerarquía de roles (el bot puede sancionar, pero el usuario no debe poder sancionar a roles iguales o superiores)
    if miembro.top_role >= ctx.author.top_role:
        embed = discord.Embed(
            description=f"⛔ No puedes silenciar a {miembro.mention} porque tiene un rol igual o superior al tuyo.",
            color=discord.Color.dark_red()
        )
        await ctx.send(embed=embed)
        return
    try:
        await miembro.kick(reason=razon)
        embed = discord.Embed(
            title="👢 Usuario expulsado",
            description=f"{miembro.mention} ha sido expulsado.\nRazón: {razon}",
            color=discord.Color.orange()
        )
        await ctx.send(embed=embed)
    except discord.Forbidden:
        await ctx.send(embed=discord.Embed(title="⛔ Permiso denegado", description="No tengo permisos suficientes para expulsar a ese usuario.", color=discord.Color.dark_red()))
    except Exception as e:
        await ctx.send(f"No se pudo expulsar a {miembro.mention if miembro else 'usuario'}. Error: {e}")

@kick.error
async def kick_error(ctx, error):
    if isinstance(error, commands.MissingRequiredArgument):
        embed = discord.Embed(
            title="👢 Uso del comando kick",
            description="**Expulsa a un usuario del servidor.**\n\nUso: `!kick @usuario [razón]`\nEjemplo: `!kick @Pepe spam`",
            color=discord.Color.red()
        )
        embed.set_footer(text="Solo administradores o moderadores pueden usar este comando.")
        await ctx.send(embed=embed)
    elif isinstance(error, commands.MissingPermissions):
        embed = discord.Embed(
            title="⛔ Permiso denegado",
            description="🚫 **Te hacen falta permisos para usar este comando.**\n\nSolo usuarios con permisos pueden usar este comando.",
            color=discord.Color.dark_red()
        )
        await ctx.send(embed=embed)

    else:
        await ctx.send(f"Ocurrió un error: {str(error)}")



# Comando pvp para 1v1 entre jugadores con Pokémon
@bot.command()
@commands.cooldown(1, 60, commands.BucketType.user)
async def pvp(ctx, *args):
    await ctx.send("⚠️ El comando PvP está en proceso de actualización y actualmente deshabilitado. ¡Pronto estará disponible!")


# Handler de error para cooldown de pvp
@bot.event
async def on_command_error(ctx, error):
    from discord.ext import commands
    if isinstance(error, commands.CommandNotFound):
        await ctx.send("❌ Ese comando no existe. Usa `!ayuda` o revisa los comandos disponibles.")
        return
    if hasattr(ctx, 'command') and ctx.command:
        if ctx.command.name == 'pvp' and isinstance(error, commands.CommandOnCooldown):
            restante = int(error.retry_after)
            await ctx.send(f"⏳ Espera {restante} segundos antes de volver a usar el comando pvp.")
            return
        if ctx.command.name in ['mute', 'ban', 'kick'] and isinstance(error, commands.MissingRequiredArgument):
            mensajes = {
                'mute': "🔇 Uso del comando mute\n**Silencia a un usuario durante X minutos.**\n\nUso: `!mute @usuario [minutos]`\nEjemplo: `!mute @usuario 5`",
                'ban': "🔨 Uso del comando ban\n**Banea a un usuario del servidor.**\n\nUso: `!ban @usuario [razón]`\nEjemplo: `!ban @Pepe spam`",
                'kick': "👢 Uso del comando kick\n**Expulsa a un usuario del servidor.**\n\nUso: `!kick @usuario [razón]`\nEjemplo: `!kick @Pepe spam`"
            }
            embed = discord.Embed(
                title=f"Uso del comando {ctx.command.name}",
                description=mensajes[ctx.command.name],
                color=discord.Color.red()
            )
            embed.set_footer(text="Solo administradores o moderadores pueden usar este comando.")
            await ctx.send(embed=embed)
            return
    raise error


@bot.command()
async def event(ctx):
    """Evento aleatorio: aparece un Pokémon salvaje según el hábitat y probabilidad realista."""
    import aiohttp
    import random
    # --- Cooldown persistente robusto + cooldown corto ---
    import tempfile
    COOLDOWN_FILE = 'event_cooldown.json'
    USOS_MAX = 5
    TIEMPO_COOLDOWN = 600  # 10 minutos en segundos
    user_id = str(ctx.author.id)
    cooldown_data = {}
    try:
        if not os.path.exists(COOLDOWN_FILE):
            with open(COOLDOWN_FILE, 'w') as f:
                json.dump({}, f)
        with open(COOLDOWN_FILE, 'r') as f:
            cooldown_data = json.load(f)
    except Exception:
        cooldown_data = {}
    now = int(time.time())
    user_data = cooldown_data.get(user_id, {"usos": 0, "inicio": 0, "ultimo": 0})
    TIEMPO_COOLDOWN_CORTO = 60  # 60 segundos entre usos
    # Si han pasado más de 10 minutos desde el primer uso, reiniciar contador
    if now - user_data.get("inicio", 0) > TIEMPO_COOLDOWN:
        user_data = {"usos": 0, "inicio": now, "ultimo": 0}
    # Si ya usó 5 veces, bloquear hasta que pasen 10 minutos
    if user_data["usos"] >= USOS_MAX:
        espera = TIEMPO_COOLDOWN - (now - user_data["inicio"])
        minutos = espera // 60
        segundos = espera % 60
        await ctx.send(f"⏳ Has alcanzado el límite de 5 usos del comando event. Espera {minutos}m {segundos}s para volver a usarlo.")
        return
    # Cooldown corto de 60 segundos entre usos
    if user_data["usos"] > 0 and now - user_data.get("ultimo", 0) < TIEMPO_COOLDOWN_CORTO:
        espera = TIEMPO_COOLDOWN_CORTO - (now - user_data.get("ultimo", 0))
        await ctx.send(f"⏳ Debes esperar {espera} segundos antes de volver a usar el comando event.")
        return
    if user_data["usos"] == 0:
        user_data["inicio"] = now
    user_data["usos"] += 1
    user_data["ultimo"] = now
    cooldown_data[user_id] = user_data
    # Guardado atómico para evitar corrupción
    try:
        with tempfile.NamedTemporaryFile('w', delete=False, dir='.') as tf:
            json.dump(cooldown_data, tf)
            tempname = tf.name
        os.replace(tempname, COOLDOWN_FILE)
    except Exception as e:
        print(f"[ERROR] No se pudo guardar {COOLDOWN_FILE}: {e}")
    # --- Fin cooldown persistente robusto + cooldown corto ---
    # Mensajes de contexto
    contextos = [
        "Mientras paseabas por {lugar}, el ambiente era especial. De repente, un Pokémon salvaje aparece y te ataca agresivamente... ¡Prepárate para la batalla!",
        "Explorando {lugar}, sientes una presencia extraña. Un Pokémon salvaje salta desde las sombras y te desafía.",
        "En tu travesía por {lugar}, un Pokémon salvaje se cruza en tu camino y te mira con hostilidad. ¡Es hora de luchar!"
    ]
    # Obtener lista completa de especies de la PokéAPI
    async with aiohttp.ClientSession() as session:
        async with session.get('https://pokeapi.co/api/v2/pokemon-species?limit=10000') as resp:
            data = await resp.json()
            pokes = data['results']
        # --- Selección de Pokémon rival según el Pokémon del usuario ---
        inventario = cargar_inventario()
        user_id = str(ctx.author.id)
        pokes_usuario = inventario.get(user_id, {}).get('pokemones', [])
        # Si el usuario no tiene pokémon, usar lógica original (no puede pelear igual)
        if not pokes_usuario:
            def clasificar_pokemon(poke):
                poke_id = int(poke['url'].split('/')[-2])
                if poke_id <= 151:
                    return 'comun'
                elif poke_id <= 251:
                    return 'poco_comun'
                elif poke_id <= 649:
                    return 'raro'
                else:
                    return 'legendario'
            comunes = [p for p in pokes if clasificar_pokemon(p)=='comun']
            poco_comunes = [p for p in pokes if clasificar_pokemon(p)=='poco_comun']
            raros = [p for p in pokes if clasificar_pokemon(p)=='raro']
            legendarios = [p for p in pokes if clasificar_pokemon(p)=='legendario']
            roll = random.random()
            if roll < 0.01 and legendarios:
                poke_salvaje = random.choice(legendarios)
            elif roll < 0.10 and raros:
                poke_salvaje = random.choice(raros)
            elif roll < 0.30 and poco_comunes:
                poke_salvaje = random.choice(poco_comunes)
            else:
                poke_salvaje = random.choice(comunes)
        else:
            # Tomar el Pokémon de mayor nivel del usuario
            poke_usuario_fuerte = max(pokes_usuario, key=lambda p: p.get('nivel', 1))
            nivel_usuario = poke_usuario_fuerte.get('nivel', 1)
            # Clasificación de rareza
            def clasificar_pokemon(poke):
                poke_id = int(poke['url'].split('/')[-2])
                if poke_id <= 151:
                    return 'comun'
                elif poke_id <= 251:
                    return 'poco_comun'
                elif poke_id <= 649:
                    return 'raro'
                else:
                    return 'legendario'
            comunes = [p for p in pokes if clasificar_pokemon(p)=='comun']
            poco_comunes = [p for p in pokes if clasificar_pokemon(p)=='poco_comun']
            raros = [p for p in pokes if clasificar_pokemon(p)=='raro']
            legendarios = [p for p in pokes if clasificar_pokemon(p)=='legendario']
            # Aumentar dificultad según nivel del usuario
            if nivel_usuario < 20:
                pool = comunes * 5 + poco_comunes * 2 + raros
            elif nivel_usuario < 40:
                pool = comunes * 2 + poco_comunes * 4 + raros * 2 + legendarios
            elif nivel_usuario < 60:
                pool = poco_comunes * 2 + raros * 4 + legendarios * 2
            else:
                pool = raros * 2 + legendarios * 5
            poke_salvaje = random.choice(pool)
        # ...resto del código sin cambios...
        # Lugar aleatorio flavor
        lugares_canon = [
            'Cueva Brillante', 'Cueva Diglett', 'Cueva Unión', 'Bosque Verde', 'Bosque Petalia', 'Bosque Azulejo',
            'Ruta 1', 'Ruta 2', 'Pradera Amarilla', 'Monte Corona', 'Monte Moon', 'Monte Pírico', 'Isla Suprema',
            'Ruinas Alfa', 'Desierto Hoenn', 'Zona Safari', 'Zona Rocosa', 'Islas Espuma', 'Ruta 20', 'Costa Hanada',
            'Ciudad Carmín', 'Ciudad Trigal', 'Ciudad Luminalia', 'Lago Valor', 'Río Celeste', 'Orilla Azul',
            'Cueva', 'Bosque', 'Pradera', 'Montaña', 'Isla', 'Ruinas', 'Desierto', 'Ciudad', 'Lago', 'Río', 'Orilla'
        ]
        lugar = random.choice(lugares_canon)
        # Obtener sprite y nivel aleatorio

        nombre_poke = poke_salvaje['name']
        async with session.get(f'https://pokeapi.co/api/v2/pokemon/{nombre_poke}') as resp:
            poke_data = await resp.json()
            sprite = poke_data['sprites']['front_default']
            tipos = [t['type']['name'] for t in poke_data['types']]
            tipo_emojis = {
                "water": "<:agua:1467424888506810604>",
                "fairy": "<:hada:1467424927073439960>",
                "poison": "<:veneno:1467424953807802491>",
                "grass": "<:planta:1467424969578250271>",
                "normal": "<:comun:1467424982815608945>",
                "dragon": "<:dragon:1467424995826466817>",
                "ice": "<:hielo:1467425008757510156>",
                "rock": "<:roca:1467425024783679619>",
                "ground": "<:tierra:1467425152986910791>",
                "fire": "<:fuego:1467425039807807540>",
                "steel": "<:acero:1467425060061970482>",
                "dark": "<:siniestro:1467425074960269427>",
                "psychic": "<:psiquico:1467425090718273707>",
                "ghost": "<:fantasma:1467425105058467841>",
                "flying": "<:volador:1467425119684005953>",
                "bug": "<:insecto:1467425173450788936>",
                "electric": "<:electrico:1467425212436840472>",
                "fighting": "🥊"
            }
            emojis_tipos = ' '.join([tipo_emojis.get(t, '❓') for t in tipos])
            tipos_str = '/'.join([t.capitalize() for t in tipos])
        contexto = random.choice(contextos).format(lugar=lugar)
        embed = discord.Embed(
            title=f"🌲✨¡Un Pokémon salvaje apareció!✨🌲",
            description=f"{contexto}\n\n**Pokémon atacante:** {emojis_tipos} {nombre_poke.title()} ({tipos_str})\n**🔢 Nivel:** ???\n**📍 Lugar:** {lugar}\n\n¡Prepárate para la batalla y elige tu mejor Pokémon!",
            color=discord.Color.magenta()
        )
        embed.set_thumbnail(url=sprite)
        await ctx.send(embed=embed)
        # --- Definir nivel del Pokémon salvaje aquí, después de la selección ---
        mega_ultra_super = [
            'rayquaza-mega', 'mewtwo-mega-x', 'mewtwo-mega-y', 'lucario-mega', 'gengar-mega',
            'nihilego', 'buzzwole', 'pheromosa', 'xurkitree', 'celesteela', 'kartana', 'guzzlord', 'poipole', 'naganadel', 'stakataka', 'blacephalon',
            'eternatus', 'necrozma-dawn', 'necrozma-dusk', 'necrozma-ultra', 'zacian-crowned', 'zamacenta-crowned', 'calyrex-shadow', 'calyrex-ice'
        ]
        roll_super = random.random()
        if roll_super < 0.05:
            nombre_poke = random.choice(mega_ultra_super)
            nivel_salvaje = 1000
        else:
            import aiohttp
            nivel_evolucion = None
            async with aiohttp.ClientSession() as session_evo:
                async with session_evo.get(f'https://pokeapi.co/api/v2/pokemon-species/{nombre_poke}') as resp_evo:
                    if resp_evo.status == 200:
                        data_evo = await resp_evo.json()
                        if data_evo['evolution_chain']:
                            evo_chain_url = data_evo['evolution_chain']['url']
                            async with session_evo.get(evo_chain_url) as evo_resp:
                                if evo_resp.status == 200:
                                    evo_chain = await evo_resp.json()
                                    chain = evo_chain['chain']
                                    current = chain
                                    found = False
                                    while True:
                                        if current['species']['name'] == nombre_poke.lower():
                                            found = True
                                            break
                                        if current['evolves_to']:
                                            current = current['evolves_to'][0]
                                        else:
                                            break
                                    if found and 'evolves_to' in current and current['evolves_to']:
                                        detalles = current['evolves_to'][0].get('evolution_details', [{}])[0]
                                        nivel_evolucion = detalles.get('min_level')
            poke_id = int(poke_salvaje['url'].split('/')[-2])
            if poke_id <= 151:
                rareza = 'comun'
            elif poke_id <= 251:
                rareza = 'poco_comun'
            elif poke_id <= 649:
                rareza = 'raro'
            else:
                rareza = 'legendario'
            min_nivel = max(1, nivel_usuario)
            max_nivel = min_nivel + 5
            if nivel_evolucion:
                max_nivel = min(nivel_evolucion, max_nivel)
            if min_nivel > max_nivel:
                min_nivel = max_nivel = max_nivel if nivel_evolucion else min_nivel
            nivel_salvaje = random.randint(min_nivel, max_nivel)

        # --- Menú de selección de Pokémon del usuario ---
        inventario = cargar_inventario()
        user_id = str(ctx.author.id)
        pokes_usuario = inventario.get(user_id, {}).get('pokemones', [])
        if not pokes_usuario:
            await ctx.send(f"{ctx.author.mention} no tienes Pokémon en tu inventario para participar en el evento.")
            return

        # Mostrar solo nombre y nivel en el menú de selección (sin emojis ni IDs)
        opciones = []
        import re
        def limpiar_nombre(nombre):
            # Elimina cualquier emoji custom y espacios extra
            return re.sub(r"^<:[^:]+:\d+>\s*", "", nombre).strip()
        for poke in pokes_usuario:
            nombre = poke.get('nombre', 'Desconocido')
            nivel = poke.get('nivel', 1)
            # Elimina emojis custom y cualquier ID
            nombre_limpio = limpiar_nombre(nombre)
            label = f"{nombre_limpio.title()} (Nv. {nivel})"
            # Codificamos nombre y nivel en el value, separados por ||
            opciones.append(discord.SelectOption(label=label, value=f"{nombre_limpio.lower()}||{nivel}"))

        class SeleccionaPokeView(View):
            def __init__(self):
                super().__init__(timeout=60)
                self.select = Select(placeholder="Elige tu Pokémon para el evento", options=opciones, min_values=1, max_values=1)
                self.select.callback = self.select_callback
                self.add_item(self.select)
                self.poke_elegido = None

            async def select_callback(self, interaction):
                if interaction.user != ctx.author:
                    await interaction.response.send_message("Solo el usuario que inició el evento puede seleccionar.", ephemeral=True)
                    return
                # Extraemos nombre y nivel del value
                value = self.select.values[0]
                if '||' in value:
                    nombre, nivel = value.split('||')
                    self.poke_elegido = nombre
                    self.nivel_elegido = int(nivel)
                else:
                    self.poke_elegido = value
                    self.nivel_elegido = 1
                await interaction.response.send_message(f"Has elegido a **{self.poke_elegido.title()}** para el evento. ¡Preparando batalla!", ephemeral=True)
                self.stop()

        view = SeleccionaPokeView()
        msg = await ctx.send(f"{ctx.author.mention} selecciona el Pokémon que usarás en el evento:", view=view)
        await view.wait()
        await msg.edit(view=None)
        if not hasattr(view, 'poke_elegido') or not view.poke_elegido:
            await ctx.send("No se seleccionó ningún Pokémon. Evento cancelado.")
            return
        # Definir el nivel del Pokémon salvaje aquí, usando el nivel del Pokémon elegido
        nivel_usuario = getattr(view, 'nivel_elegido', 1)
        # Recalcular nivel_salvaje (excepto si es mega_ultra_super)
        if nombre_poke not in mega_ultra_super:
            nivel_evolucion = None
            async with aiohttp.ClientSession() as session_evo:
                async with session_evo.get(f'https://pokeapi.co/api/v2/pokemon-species/{nombre_poke}') as resp_evo:
                    if resp_evo.status == 200:
                        data_evo = await resp_evo.json()
                        if data_evo['evolution_chain']:
                            evo_chain_url = data_evo['evolution_chain']['url']
                            async with session_evo.get(evo_chain_url) as evo_resp:
                                if evo_resp.status == 200:
                                    evo_chain = await evo_resp.json()
                                    chain = evo_chain['chain']
                                    current = chain
                                    found = False
                                    while True:
                                        if current['species']['name'] == nombre_poke.lower():
                                            found = True
                                            break
                                        if current['evolves_to']:
                                            current = current['evolves_to'][0]
                                        else:
                                            break
                                    if found and 'evolves_to' in current and current['evolves_to']:
                                        detalles = current['evolves_to'][0].get('evolution_details', [{}])[0]
                                        nivel_evolucion = detalles.get('min_level')
            poke_id = int(poke_salvaje['url'].split('/')[-2])
            if poke_id <= 151:
                rareza = 'comun'
            elif poke_id <= 251:
                rareza = 'poco_comun'
            elif poke_id <= 649:
                rareza = 'raro'
            else:
                rareza = 'legendario'
            min_nivel = max(1, nivel_usuario)
            max_nivel = min_nivel + 5
            if nivel_evolucion:
                max_nivel = min(nivel_evolucion, max_nivel)
            if min_nivel > max_nivel:
                min_nivel = max_nivel = max_nivel if nivel_evolucion else min_nivel
            nivel_salvaje = random.randint(min_nivel, max_nivel)

        # --- Simulación de batalla de 4 turnos ---
        # Obtener datos del Pokémon del usuario
        # Buscar el Pokémon seleccionado por nombre limpio (sin emoji)
        poke_usuario = next((p for p in pokes_usuario if limpiar_nombre(p.get('nombre','')).lower() == view.poke_elegido.lower()), None)
        if not poke_usuario:
            await ctx.send("Error: No se encontró el Pokémon seleccionado en tu inventario.")
            return
        nombre_usuario = poke_usuario.get('nombre', 'Desconocido')
        # nivel_usuario ya está definido arriba según la selección
        # Limpiar el nombre antes de consultar la PokéAPI
        import re
        nombre_usuario_limpio = re.sub(r"^<:[^:]+:\d+>\s*", "", nombre_usuario).strip()
        # Obtener datos de la PokéAPI
        async with aiohttp.ClientSession() as session3:
            async with session3.get(f'https://pokeapi.co/api/v2/pokemon/{nombre_usuario_limpio.lower()}') as resp:
                poke_data_usuario = await resp.json()
            async with session3.get(f'https://pokeapi.co/api/v2/pokemon/{nombre_poke}') as resp:
                poke_data_salvaje = await resp.json()
        # Stats base y fórmula de vida
        # Estadísticas igual que en pvp: base + nivel
        base_hp_u = poke_data_usuario['stats'][0]['base_stat']
        base_atk_u = poke_data_usuario['stats'][1]['base_stat']
        base_def_u = poke_data_usuario['stats'][2]['base_stat']
        base_spa_u = poke_data_usuario['stats'][3]['base_stat']
        base_spd_u = poke_data_usuario['stats'][4]['base_stat']
        base_spe_u = poke_data_usuario['stats'][5]['base_stat']
        base_hp_s = poke_data_salvaje['stats'][0]['base_stat']
        base_atk_s = poke_data_salvaje['stats'][1]['base_stat']
        base_def_s = poke_data_salvaje['stats'][2]['base_stat']
        base_spa_s = poke_data_salvaje['stats'][3]['base_stat']
        base_spd_s = poke_data_salvaje['stats'][4]['base_stat']
        base_spe_s = poke_data_salvaje['stats'][5]['base_stat']
        # Fórmula estándar Pokémon
        def calc_hp(base, nivel, iv=15, ev=0):
            return int(((2 * base + iv + (ev // 4)) * nivel) // 100) + nivel + 10
        def calc_stat(base, nivel, iv=15, ev=0):
            return int(((2 * base + iv + (ev // 4)) * nivel) // 100) + 5

        hp_u = calc_hp(base_hp_u, nivel_usuario)
        atk_u = calc_stat(base_atk_u, nivel_usuario)
        def_u = calc_stat(base_def_u, nivel_usuario)
        spa_u = calc_stat(base_spa_u, nivel_usuario)
        spd_u = calc_stat(base_spd_u, nivel_usuario)
        spe_u = calc_stat(base_spe_u, nivel_usuario)
        # Usar nivel_salvaje para el Pokémon enemigo
        hp_s = calc_hp(base_hp_s, nivel_salvaje)
        atk_s = calc_stat(base_atk_s, nivel_salvaje)
        def_s = calc_stat(base_def_s, nivel_salvaje)
        spa_s = calc_stat(base_spa_s, nivel_salvaje)
        spd_s = calc_stat(base_spd_s, nivel_salvaje)
        spe_s = calc_stat(base_spe_s, nivel_salvaje)
        # Movimientos (primeros 4 válidos)
        moves_u = [m['move']['name'] for m in poke_data_usuario['moves'][:4]]
        moves_s = [m['move']['name'] for m in poke_data_salvaje['moves'][:4]]
        # Si no hay movimientos, usar Tackle
        if not moves_u:
            moves_u = ['tackle']
        if not moves_s:
            moves_s = ['tackle']
        # Obtener nombres y emojis de ataques
        emoji_pool = ['⚡','🔥','💧','🍃','❄️','🥊','☠️','🌍','🕊️','🔮','🐞','🪨','👻','🐉','🌑','⚙️','🧚']
        ataques_usuario = []
        async with aiohttp.ClientSession() as session4:
            for i, move in enumerate(moves_u):
                async with session4.get(f'https://pokeapi.co/api/v2/move/{move}') as resp:
                    if resp.status == 200:
                        move_data = await resp.json()
                        nombre = move_data['names'][5]['name'] if len(move_data['names']) > 5 else move_data['name']
                        emoji = emoji_pool[i%len(emoji_pool)]
                        power = move_data.get('power') or 40
                        ataques_usuario.append({'nombre': nombre, 'emoji': emoji, 'power': power, 'id': move})
        ataques_salvaje = []
        async with aiohttp.ClientSession() as session5:
            for i, move in enumerate(moves_s):
                async with session5.get(f'https://pokeapi.co/api/v2/move/{move}') as resp:
                    if resp.status == 200:
                        move_data = await resp.json()
                        nombre = move_data['names'][5]['name'] if len(move_data['names']) > 5 else move_data['name']
                        power = move_data.get('power') or 40
                        ataques_salvaje.append({'nombre': nombre, 'power': power, 'id': move})
        # Batalla de 4 turnos
        log = []
        hp_actual_u = hp_u
        hp_actual_s = hp_s
        def barra_vida(actual, total, length=10):
            llenos = int(length * max(0, actual) / total)
            vacios = length - llenos
            return '🟩'*llenos + '⬛'*vacios

        # Definir función de daño
        def calcular_dano(nivel, atk, def_stat, power):
            base = (((2 * nivel / 5 + 2) * atk * power / def_stat) / 50) + 2
            variacion = random.randint(85, 100) / 100
            return max(1, int(base * variacion))

        # Crear embed inicial y agregar reacciones
        desc_ataques = ''
        for a in ataques_usuario:
            dmg_aprox = calcular_dano(nivel_usuario, atk_u, def_s, a['power'])
            desc_ataques += f"{a['emoji']} {a['nombre']}: ~{dmg_aprox} de daño\n"
        desc_ataques = desc_ataques.strip()
        embed_batalla = discord.Embed(
            title=f"¡Batalla Pokémon! ⚔️ (Turno 1/4)",
            description=f"Entrenador: {ctx.author.mention}\n\nDaño estimado de tus ataques:\n{desc_ataques}",
            color=discord.Color.blue()
        )
        barra_u = barra_vida(hp_actual_u, hp_u)
        barra_s = barra_vida(hp_actual_s, hp_s)
        embed_batalla.add_field(
            name=f"{nombre_usuario.title()} (Tú)",
            value=f"Nivel: {nivel_usuario}\nVida:\n{barra_u} `{max(0,hp_actual_u)}/{hp_u}`\n\nAtaque: {atk_u}\nDefensa: {def_u}\nVelocidad: {spe_u}",
            inline=True
        )
        embed_batalla.add_field(
            name=f"{nombre_poke.title()} (Enemigo)",
            value=f"Nivel: {nivel_salvaje}\nVida:\n{barra_s} `{max(0,hp_actual_s)}/{hp_s}`\n\nAtaque: {atk_s}\nDefensa: {def_s}\nVelocidad: {spe_s}",
            inline=True
        )
        embed_batalla.set_thumbnail(url=poke_data_usuario['sprites']['front_default'])
        embed_batalla.set_image(url=poke_data_salvaje['sprites']['front_default'])
        msg_batalla = await ctx.send(embed=embed_batalla)
        for a in ataques_usuario:
            await msg_batalla.add_reaction(a['emoji'])

        ataques_usuario_turnos = ataques_usuario.copy()
        ultimo_ataque_usuario = ""
        ultimo_dmg_usuario = 0
        ultimo_ataque_rival = ""
        ultimo_dmg_rival = 0
        for turno in range(1, 5):
            def check(reaction, user):
                return user == ctx.author and str(reaction.emoji) in [a['emoji'] for a in ataques_usuario_turnos] and reaction.message.id == msg_batalla.id
            try:
                reaction, user = await bot.wait_for('reaction_add', timeout=30.0, check=check)
            except asyncio.TimeoutError:
                # Derrota automática por no atacar
                inventario = cargar_inventario()
                user_id = str(ctx.author.id)
                perdida = random.randint(50, 150)
                inventario.setdefault(user_id, {})
                inventario[user_id]["monedas"] = max(0, inventario[user_id].get("monedas", 0) - perdida)
                guardar_inventario(inventario)
                embed_derrota = discord.Embed(
                    title="⏰ Derrota por tiempo agotado ⏰",
                    description=f"{ctx.author.mention} no atacó a tiempo y perdió **{perdida} monedas**. ¡Sigue entrenando para mejorar!",
                    color=discord.Color.red()
                )
                embed_derrota.set_thumbnail(url=poke_data_salvaje['sprites']['front_default'])
                embed_derrota.set_footer(text="PokéDex Across Bot | Evento Celebration")
                await ctx.send(embed=embed_derrota)
                return
            ataque_elegido = next(a for a in ataques_usuario_turnos if a['emoji'] == str(reaction.emoji))
            # Eliminar la reacción utilizada
            await msg_batalla.clear_reaction(ataque_elegido['emoji'])
            ataques_usuario_turnos = [a for a in ataques_usuario_turnos if a['emoji'] != ataque_elegido['emoji']]
            ataque_rival = random.choice(ataques_salvaje)
            # Probabilidad de fallo (15%) para ambos ataques
            fallo_usuario = random.random() < 0.15
            fallo_rival = random.random() < 0.15
            if fallo_usuario:
                dmg_usuario = 0
            else:
                dmg_usuario = calcular_dano(nivel_usuario, atk_u, def_s, ataque_elegido['power'])
            if fallo_rival:
                dmg_rival = 0
            else:
                dmg_rival = calcular_dano(nivel_salvaje, atk_s, def_u, ataque_rival['power'])
            hp_actual_s -= dmg_usuario
            hp_actual_u -= dmg_rival
            # Guardar para mostrar en el siguiente turno
            if fallo_usuario:
                ultimo_ataque_usuario = f"{ataque_elegido['nombre']} (falló)"
            else:
                ultimo_ataque_usuario = ataque_elegido['nombre']
            ultimo_dmg_usuario = dmg_usuario
            if fallo_rival:
                ultimo_ataque_rival = f"{ataque_rival['nombre']} (falló)"
            else:
                ultimo_ataque_rival = ataque_rival['nombre']
            ultimo_dmg_rival = dmg_rival
            log.append(f"{nombre_usuario} usó {ultimo_ataque_usuario} y causó {ultimo_dmg_usuario} de daño. {nombre_poke.title()} usó {ultimo_ataque_rival} y causó {ultimo_dmg_rival} de daño.")
            # Actualizar embed
            desc_ataques = ''
            for a in ataques_usuario_turnos:
                dmg_aprox = calcular_dano(nivel_usuario, atk_u, def_s, a['power'])
                desc_ataques += f"{a['emoji']} {a['nombre']}: ~{dmg_aprox} de daño\n"
            desc_ataques = desc_ataques.strip()
            embed_batalla = discord.Embed(
                title=f"¡Batalla Pokémon! ⚔️ (Turno {turno+1}/4)",
                description=f"Entrenador: {ctx.author.mention}\n\nDaño estimado de tus ataques:\n{desc_ataques}",
                color=discord.Color.blue()
            )
            barra_u = barra_vida(hp_actual_u, hp_u)
            barra_s = barra_vida(hp_actual_s, hp_s)
            embed_batalla.add_field(
                name=f"{nombre_usuario.title()} (Tú)",
                value=f"Nivel: {nivel_usuario}\nVida:\n{barra_u} `{max(0,hp_actual_u)}/{hp_u}`\n\nAtaque: {atk_u}\nDefensa: {def_u}\nVelocidad: {spe_u}",
                inline=True
            )
            embed_batalla.add_field(
                name=f"{nombre_poke.title()} (Enemigo)",
                value=f"Nivel: {nivel_salvaje}\nVida:\n{barra_s} `{max(0,hp_actual_s)}/{hp_s}`\n\nAtaque: {atk_s}\nDefensa: {def_s}\nVelocidad: {spe_s}",
                inline=True
            )
            if turno > 0:
                embed_batalla.add_field(
                    name="Resumen del turno anterior",
                    value=f"{nombre_usuario} usó {ultimo_ataque_usuario} y causó {ultimo_dmg_usuario} de daño. {nombre_poke.title()} usó {ultimo_ataque_rival} y causó {ultimo_dmg_rival} de daño.",
                    inline=False
                )
            embed_batalla.set_thumbnail(url=poke_data_usuario['sprites']['front_default'])
            embed_batalla.set_image(url=poke_data_salvaje['sprites']['front_default'])
            await msg_batalla.edit(embed=embed_batalla)
            if hp_actual_u <= 0 or hp_actual_s <= 0:
                break
        # Mostrar resultado final
        if hp_actual_u > 0 and hp_actual_s <= 0:
            resultado = f"¡{ctx.author.mention} ha ganado la batalla!"
            victoria = True
        elif hp_actual_s > 0 and hp_actual_u <= 0:
            resultado = f"{nombre_poke.title()} ha ganado la batalla. ¡Mejor suerte la próxima vez!"
            victoria = False
        else:
            if hp_actual_u > hp_actual_s:
                resultado = f"¡{ctx.author.mention} ha ganado la batalla por mayor vida!"
                victoria = True
            else:
                resultado = f"{nombre_poke.title()} ha ganado la batalla por mayor vida."
                victoria = False

        # Mostrar embed de victoria o derrota
        if victoria:
            # Otorgar monedas y subir de nivel
            recompensa = random.randint(100, 300)
            inventario = cargar_inventario()
            user_id = str(ctx.author.id)
            inventario.setdefault(user_id, {})
            inventario[user_id]["monedas"] = inventario[user_id].get("monedas", 0) + recompensa
            # Subir de nivel al Pokémon
            for poke in inventario[user_id].get('pokemones', []):
                if poke.get('nombre','').lower() == nombre_usuario.lower():
                    poke['nivel'] = poke.get('nivel', 1) + 1
                    break
            guardar_inventario(inventario)

            embed_victoria = discord.Embed(
                title="🎉¡Victoria Pokémon!🎉",
                description=f"{ctx.author.mention} ha ganado el duelo con {nombre_poke.title()}!",
                color=discord.Color.purple()
            )
            embed_victoria.set_thumbnail(url=poke_data_salvaje['sprites']['front_default'])
            embed_victoria.add_field(
                name="Premio",
                value=f"🏅 ¡Felicidades, eres el campeón del evento!\n"
                      f"Has ganado **{recompensa} monedas** y tu Pokémon **{nombre_usuario.title()}** subió a nivel **{nivel_usuario+1}**.",
                inline=False
            )

            embed_victoria.set_footer(text="PokéDex Across Bot | Evento Celebration")
            await ctx.send(embed=embed_victoria)

            # Secuencia de captura con botones y emojis SOLO tras victoria
            # Obtener inventario del usuario
            inventario = cargar_inventario()
            user_id = str(ctx.author.id)
            items = inventario.get(user_id, {
                "pokebolas": 0,
                "super_ball": 0,
                "ultra_ball": 0,
                "master_ball": 0,
                "evo_ball": 0
            })
            pokeballs_all = [
                {"nombre": "Pokébola", "emoji": "<:pokeball:1467336778150314105>", "clave": "pokebolas", "prob": 1.0},
                {"nombre": "Super Ball", "emoji": "<:superball:1467336845875744879>", "clave": "super_ball", "prob": 1.5},
                {"nombre": "Ultra Ball", "emoji": "<:ultraball:1467336881287991593>", "clave": "ultra_ball", "prob": 2.0},
                {"nombre": "Master Ball", "emoji": "<:masterball:1467336678690787472>", "clave": "master_ball", "prob": 100.0},
                {"nombre": "Evo Ball", "emoji": "<:evoball:1467336811654418442>", "clave": "evo_ball", "prob": 2.5}
            ]
            # Filtrar solo las pokébolas que el usuario tiene
            pokeballs = [ball for ball in pokeballs_all if items.get(ball["clave"], 0) > 0]
            if not pokeballs:
                await ctx.send(f"{ctx.author.mention} no tienes ninguna pokébola para intentar la captura. Compra más en la tienda o gana drops.")
                return
            embed_captura = discord.Embed(
                title=f"🪄 {ctx.author.display_name} selecciona una Pokébola 🪄",
                description=f"{ctx.author.mention} elige el tipo de pokébola que quieres usar para intentar la captura. ¡Mucha suerte!\n\n"
                            f"<:pokeball:1467336778150314105> Pokébola  |  <:superball:1467336845875744879> Super Ball  |  <:ultraball:1467336881287991593> Ultra Ball  |  <:masterball:1467336678690787472> Master Ball  |  <:evoball:1467336811654418442> Evo Ball",
                color=discord.Color.purple()
            )
            embed_captura.set_thumbnail(url=poke_data_salvaje['sprites']['front_default'])
            embed_captura.set_footer(text="PokéDex Across Bot | ¡Atrápalos ya!")
            # Crear vista de botones
            class PokeballView(View):
                def __init__(self, usuario):
                    super().__init__(timeout=20)
                    self.usuario = usuario
                    self.eleccion = None
                    for ball in pokeballs:
                        btn = Button(label=ball["nombre"], emoji=ball["emoji"], style=discord.ButtonStyle.primary, custom_id=ball["clave"])
                        btn.callback = self.make_callback(ball["clave"])
                        self.add_item(btn)
                def make_callback(self, clave):
                    async def callback(interaction):
                        if interaction.user != self.usuario:
                            await interaction.response.send_message("Solo tú puedes elegir la pokébola.", ephemeral=True)
                            return
                        self.eleccion = clave
                        await interaction.response.send_message(f"Has elegido la pokébola.", ephemeral=True)
                        self.stop()
                    return callback
            view = PokeballView(ctx.author)
            msg_captura = await ctx.send(embed=embed_captura, view=view)
            await view.wait()
            await msg_captura.edit(view=None)
            if not view.eleccion:
                await ctx.send("⏰ Tiempo agotado. El Pokémon salvaje escapó.")
                return
            # Determinar rareza
            rareza = 'comun'
            poke_id = int(poke_salvaje['url'].split('/')[-2])
            if poke_id <= 151:
                rareza = 'comun'
            elif poke_id <= 251:
                rareza = 'poco_comun'
            elif poke_id <= 649:
                rareza = 'raro'
            else:
                rareza = 'legendario'
            base_probas = {'comun': 0.7, 'poco_comun': 0.4, 'raro': 0.2, 'legendario': 0.05}
            # Buscar la pokébola elegida
            bola = next(b for b in pokeballs if b['clave'] == view.eleccion)
            # Master Ball captura siempre

            # --- Lógica de captura robusta tras elegir pokébola ---
            datos_poke = poke_data_salvaje
            nombre_captura = nombre_poke.title() if 'nombre_poke' in locals() else datos_poke['name'].title()
            nivel_captura = nivel if 'nivel' in locals() else random.randint(10, 40)
            base_hp_captura = base_hp_s if 'base_hp_s' in locals() else datos_poke['stats'][0]['base_stat']
            base_atk_captura = base_atk_s if 'base_atk_s' in locals() else datos_poke['stats'][1]['base_stat']
            base_def_captura = base_def_s if 'base_def_s' in locals() else datos_poke['stats'][2]['base_stat']
            sprite_captura = datos_poke['sprites']['front_default'] if 'sprites' in datos_poke else None
            tipo_captura = datos_poke['types'][0]['type']['name'] if 'types' in datos_poke and datos_poke['types'] else None

            # Descontar la pokébola usada
            inventario = cargar_inventario()
            user_id = str(ctx.author.id)
            if bola['clave'] in inventario.get(user_id, {}):
                inventario[user_id][bola['clave']] = max(0, inventario[user_id][bola['clave']] - 1)
                guardar_inventario(inventario)

            if bola['clave'] == 'master_ball':
                captura = True
            elif bola['clave'] == 'evo_ball':
                # --- Lógica especial Evo Ball ---
                import re
                async def buscar_evolucion_event(chain, nombre_base):
                    def normaliza_nombre(nombre):
                        return nombre.lower().replace('-', '').replace('.', '').replace(' ', '')
                    nombre_chain = normaliza_nombre(chain['species']['name'])
                    nombre_base_norm = normaliza_nombre(nombre_base)
                    if nombre_chain == nombre_base_norm:
                        if chain['evolves_to']:
                            return chain['evolves_to'][0]['species']['name']
                        else:
                            return None
                    for evo in chain.get('evolves_to', []):
                        res = await buscar_evolucion_event(evo, nombre_base)
                        if res:
                            return res
                    return None

                def limpia_nombre(nombre):
                    return re.sub(r'<.*?>|[^a-zA-Z0-9\-]', '', nombre).lower()

                nombre_limpio = limpia_nombre(nombre_captura)
                nombre_species = nombre_limpio.split('-')[0]
                captura = False
                evo_name = None
                evo_sprite = None
                tipo_evo = None
                async with aiohttp.ClientSession() as session:
                    async with session.get(f'https://pokeapi.co/api/v2/pokemon-species/{nombre_species}') as resp:
                        if resp.status == 200:
                            species_data = await resp.json()
                            if species_data['evolution_chain']:
                                evo_chain_url = species_data['evolution_chain']['url']
                                async with session.get(evo_chain_url) as evo_resp:
                                    if evo_resp.status == 200:
                                        evo_chain = await evo_resp.json()
                                        chain = evo_chain['chain']
                                        evo_name_raw = await buscar_evolucion_event(chain, nombre_species)
                                        if evo_name_raw:
                                            evo_name = evo_name_raw.title()
                                            # Obtener sprite y tipo de la evolución
                                            async with session.get(f'https://pokeapi.co/api/v2/pokemon/{evo_name_raw}') as evo_poke_resp:
                                                if evo_poke_resp.status == 200:
                                                    evo_poke_data = await evo_poke_resp.json()
                                                    evo_sprite = evo_poke_data['sprites']['front_default']
                                                    if "types" in evo_poke_data and evo_poke_data["types"]:
                                                        tipo_evo = evo_poke_data["types"][0]["type"]["name"]
                                            captura = True if evo_name else False
                if captura and evo_name:
                    inventario = cargar_inventario()
                    user_id = str(ctx.author.id)
                    inventario.setdefault(user_id, {})
                    inventario[user_id].setdefault('pokemones', []).append({
                        'nombre': evo_name,
                        'sprite': evo_sprite,
                        'tipo': tipo_evo,
                        'nivel': nivel_captura,
                        'base_hp': base_hp_captura,
                        'base_attack': base_atk_captura,
                        'base_defense': base_def_captura
                    })
                    guardar_inventario(inventario)
                    embed_ok = discord.Embed(
                        title=f"🎉 ¡Felicidades, {ctx.author.display_name}! 🎉",
                        description=f"Has capturado a {evo_name} (¡Evolucionado con Evo Ball!) <a:estrella:123456789012345678>\n\n<:evoball:1467336811654418442> ¡Pokémon evolucionado añadido a tu equipo!",
                        color=discord.Color.gold()
                    )
                    embed_ok.add_field(name="Pokémon capturado", value=f"✨ {evo_name} ✨", inline=False)
                    if evo_sprite:
                        embed_ok.set_thumbnail(url=evo_sprite)
                    embed_ok.set_footer(text="PokéDex Across Bot | ¡Atrápalos todos!")
                    await ctx.send(embed=embed_ok)
                else:
                    embed_fail = discord.Embed(
                        title=f"❌ ¡{nombre_captura} no pudo evolucionar!",
                        description=f"{ctx.author.mention} La Evo Ball no funcionó porque este Pokémon no tiene evolución disponible.",
                        color=discord.Color.red()
                    )
                    embed_fail.set_thumbnail(url=sprite_captura)
                    await ctx.send(embed=embed_fail)
            else:
                captura = random.random() < (base_probas[rareza] * bola['prob'])

            # Lógica unificada de captura exitosa para todas las pokébolas (excepto Evo Ball que ya tiene su bloque)
            if bola['clave'] != 'evo_ball':
                if captura:
                    inventario = cargar_inventario()
                    user_id = str(ctx.author.id)
                    nuevo_poke = {
                        'nombre': nombre_captura,
                        'nivel': nivel_captura,
                        'base_hp': base_hp_captura,
                        'base_attack': base_atk_captura,
                        'base_defense': base_def_captura,
                        'sprite': sprite_captura,
                        'tipo': tipo_captura
                    }
                    inventario.setdefault(user_id, {})
                    inventario[user_id].setdefault('pokemones', []).append(nuevo_poke)
                    guardar_inventario(inventario)
                    # Elegir emoji según pokébola
                    emoji_ball = bola['emoji']
                    embed_ok = discord.Embed(
                        title=f"🎉 ¡Felicidades, {ctx.author.display_name}! 🎉",
                        description=f"Has capturado a {nombre_captura} <a:estrella:123456789012345678>\n\n{emoji_ball} ¡Nuevo Pokémon añadido a tu equipo!",
                        color=discord.Color.gold()
                    )
                    embed_ok.add_field(name="Pokémon capturado", value=f"✨ {nombre_captura} ✨", inline=False)
                    if sprite_captura:
                        embed_ok.set_thumbnail(url=sprite_captura)
                    embed_ok.set_footer(text="PokéDex Across Bot | ¡Atrápalos todos!")
                    await ctx.send(embed=embed_ok)
                else:
                    embed_fail = discord.Embed(
                        title=f"❌ ¡{nombre_captura} escapó!",
                        description=f"{ctx.author.mention} El Pokémon salvaje **{nombre_captura}** escapó tras el intento de captura.",
                        color=discord.Color.red()
                    )
                    embed_fail.set_thumbnail(url=sprite_captura)
                    await ctx.send(embed=embed_fail)

        else:
            # Quitar monedas al usuario por perder
            inventario = cargar_inventario()
            user_id = str(ctx.author.id)
            perdida = random.randint(50, 150)
            inventario.setdefault(user_id, {})
            inventario[user_id]["monedas"] = max(0, inventario[user_id].get("monedas", 0) - perdida)
            guardar_inventario(inventario)
            embed_derrota = discord.Embed(
                title="😢 Derrota Pokémon 😢",
                description=f"{ctx.author.mention} ha perdido el duelo contra {nombre_poke.title()} y perdió **{perdida} monedas**. ¡Sigue entrenando para mejorar!",
                color=discord.Color.red()
            )
            embed_derrota.set_thumbnail(url=poke_data_salvaje['sprites']['front_default'])
            embed_derrota.set_footer(text="PokéDex Across Bot | Evento Celebration")
            await ctx.send(embed=embed_derrota)

webserver.keep_alive()
bot.run(DISCORD_TOKEN)

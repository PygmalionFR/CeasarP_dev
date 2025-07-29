import discord
from discord.ext import commands
import json
import os
from events.setup_channel import setup_welcome_channel  # 👈 Import du setup du canal

class GuildEvents(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.server_data = self.load_server_data()

    def load_server_data(self):
        if os.path.exists('data/servers.json'):
            with open('data/servers.json', 'r') as f:
                return json.load(f)
        return {}

    def save_server_data(self):
        with open('data/servers.json', 'w') as f:
            json.dump(self.server_data, f, indent=4)

    @commands.Cog.listener()
    async def on_guild_join(self, guild):
        server_id = str(guild.id)
        owner_id = guild.owner_id

        # Vérifier si le serveur est déjà dans les données
        if server_id not in self.server_data:
            self.server_data[server_id] = {
                'owner_id': owner_id,
                'welcome_channel_id': None,
                'log_channel_id': None,
                'film_id': None,
                'first_msg': False,
                'fondateur_id': None,
                'admin_id': None,
                'modo_id': None,
                'membreplus_id': None,
                'membre_id': None
            }
            self.save_server_data()
            print(f'✅ Serveur ajouté : {server_id} avec propriétaire {owner_id}')

            # Appeler la fonction pour créer le canal et envoyer le message
            await setup_welcome_channel(guild)  # 👈 Ajout ici

    @commands.Cog.listener()
    async def on_guild_remove(self, guild):
        server_id = str(guild.id)

        if server_id in self.server_data:
            del self.server_data[server_id]
            self.save_server_data()
            print(f'❌ Serveur supprimé : {server_id}')

async def setup(bot):
    await bot.add_cog(GuildEvents(bot))

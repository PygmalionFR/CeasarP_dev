from discord.ext import commands
from events.setup_channel import setup_welcome_channel
from utils import db

class GuildEvents(commands.Cog):
    """Tient à jour la liste des serveurs, salons et rôles utilisée par l'interface web."""

    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_ready(self):
        for guild in self.bot.guilds:
            await db.sync_guild(guild)
        await db.set_present([guild.id for guild in self.bot.guilds])

    @commands.Cog.listener()
    async def on_guild_join(self, guild):
        nouveau = not (await db.get_guild(guild.id)).get("present")
        await db.sync_guild(guild)
        if nouveau:
            await setup_welcome_channel(guild)

    @commands.Cog.listener()
    async def on_guild_remove(self, guild):
        # Les réglages sont conservés, au cas où le bot reviendrait
        await db.set_present([g.id for g in self.bot.guilds if g.id != guild.id])

    @commands.Cog.listener()
    async def on_guild_update(self, before, after):
        await db.sync_guild(after)

    @commands.Cog.listener()
    async def on_guild_channel_create(self, channel):
        await db.sync_guild(channel.guild)

    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel):
        await db.sync_guild(channel.guild)

    @commands.Cog.listener()
    async def on_guild_channel_update(self, before, after):
        await db.sync_guild(after.guild)

    @commands.Cog.listener()
    async def on_guild_role_create(self, role):
        await db.sync_guild(role.guild)

    @commands.Cog.listener()
    async def on_guild_role_delete(self, role):
        await db.sync_guild(role.guild)

    @commands.Cog.listener()
    async def on_guild_role_update(self, before, after):
        await db.sync_guild(after.guild)

async def setup(bot):
    await bot.add_cog(GuildEvents(bot))

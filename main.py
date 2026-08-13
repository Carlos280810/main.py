import asyncio
import random
import discord
from discord.ext import commands

# Configuração do bot
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

# Categorias do jogo
CATEGORIAS = ["Nome", "Animal", "Fruta", "Cor", "Objeto", "Cidade/País"]
LETRAS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

class JogoStop:
    def __init__(self, ctx):
        self.ctx = ctx
        self.jogadores = []
        self.pontos = {}
        self.rodada_atual = 0
        self.max_rodadas = 5
        self.respostas_rodada = {}
        self.stop_chamado = False

    async inicie_jogo(self):
        await self.ctx.send("🎮 **Jogo do Stop iniciado!** Digite `!entrar` nos próximos 30 segundos para participar.")
        
        # Espera jogadores entrarem
        await asyncio.sleep(30)
        
        if len(self.jogadores) < 1:
            await self.ctx.send("❌ Ninguém entrou a tempo. Jogo cancelado!")
            return

        await self.ctx.send(f"👥 **Jogadores confirmados:** {', '.join([j.mention for j in self.jogadores])}")

        for r in range(1, self.max_rodadas + 1):
            self.rodada_atual = r
            await self.jogar_rodada()

        await self.mostrar_vencedor()

    async def jogar_rodada(self):
        letra = random.choice(LETRAS)
        self.stop_chamado = False
        self.respostas_rodada = {j: {} for j in self.jogadores}

        embed = discord.Embed(
            title=f"🔔 Rodada {self.rodada_atual}/{self.max_rodadas} — Letra: **{letra}**",
            description=f"**Categorias:** {', '.join(CATEGORIAS)}\n\n"
                        f"Envie suas respostas no privado do Bot em um único texto separado por vírgulas.\n"
                        f"Exemplo: `João, Jacaré, Jaca, Amarelo, Janela, Japão`\n\n"
                        f"⏱️ Tempo limite: **2 minutos** ou digite `stop` no chat público!",
            color=discord.Color.blue()
        )
        await self.ctx.send(embed=embed)

        # Checagem de mensagens no canal público para o comando 'stop'
        def check_stop(m):
            return m.channel == self.ctx.channel and m.author in self.jogadores and m.content.lower() == "stop"

        try:
            # Espera até 120 segundos por alguém digitar 'stop'
            msg_stop = await bot.wait_for("message", check=check_stop, timeout=120)
            await self.ctx.send(f"🛑 **STOP!** Chamado por {msg_stop.author.mention}!")
        except asyncio.TimeoutError:
            await self.ctx.send("⏰ **Tempo esgotado!** Fim da rodada.")

        await self.processar_votacao(letra)

    async def processar_votacao(self, letra):
        await self.ctx.send("📊 **Iniciando fase de votação e contagem de pontos!**")

        # Organizar respostas por categoria
        for cat_index, categoria in enumerate(CATEGORIAS):
            await self.ctx.send(f"\n--- 📂 **Categoria: {categoria} (Letra {letra})** ---")
            
            respostas_cat = {}
            for jogador, respostas in self.respostas_rodada.items():
                palavra = respostas.get(cat_index, "").strip().capitalize()
                if palavra:
                    respostas_cat.setdefault(palavra, []).append(jogador)

            for palavra, lista_jogadores in respostas_cat.items():
                if not palavra.startswith(letra):
                    await self.ctx.send(f"❌ A palavra **{palavra}** não começa com a letra **{letra}**! (0 pontos)")
                    continue

                # Votação para validar a palavra
                msg_voto = await self.ctx.send(
                    f"A palavra **'{palavra}'** é válida para **{categoria}**?\n"
                    f"Reaja com 👍 para **Sim** ou 👎 para **Não** (Tempo: 15s)"
                )
                await msg_voto.add_reaction("👍")
                await msg_voto.add_reaction("👎")

                await asyncio.sleep(15)

                # Recarrega a mensagem para contar as reações
                msg_voto = await self.ctx.channel.fetch_message(msg_voto.id)
                votos_sim = next((r.count - 1 for r in msg_voto.reactions if str(r.emoji) == "👍"), 0)
                votos_nao = next((r.count - 1 for r in msg_voto.reactions if str(r.emoji) == "👎"), 0)

                if votos_sim > votos_nao:
                    # Regra de pontuação
                    if len(lista_jogadores) > 1:
                        pts = 5  # Palavra repetida = metade dos pontos
                        await self.ctx.send(f"✅ **{palavra}** aprovada! Repetida por {len(lista_jogadores)} jogadores. (+5 pts cada)")
                    else:
                        pts = 10 # Palavra única = pontuação cheia
                        await self.ctx.send(f"🌟 **{palavra}** aprovada e única! (+10 pts)")

                    for j in lista_jogadores:
                        self.pontos[j] = self.pontos.get(j, 0) + pts
                else:
                    await self.ctx.send(f"🚫 **{palavra}** foi rejeitada pela maioria! (0 pontos)")

    async def mostrar_vencedor(self):
        await self.ctx.send("🏆 **FIM DO JOGO!** 🏆")
        
        placar = sorted(self.pontos.items(), key=lambda x: x[1], reverse=True)
        
        embed = discord.Embed(title="🥇 Placar Final", color=discord.Color.gold())
        for pos, (jogador, pts) in enumerate(placar, start=1):
            embed.add_field(name=f"{pos}º Lugar", value=f"{jogador.mention}: **{pts} pontos**", inline=False)

        await self.ctx.send(embed=embed)

# Dicionário para manter instâncias ativas do jogo
jogos_ativos = {}

@bot.command()
async def stop(ctx):
    if ctx.guild.id in jogos_ativos:
        await ctx.send("Já existe uma partida em andamento neste servidor!")
        return

    jogo = JogoStop(ctx)
    jogos_ativos[ctx.guild.id] = jogo
    
    @bot.event
    async def on_message(message):
        # Permite responder respostas privadas ao bot
        if isinstance(message.channel, discord.DMChannel) and message.author in jogo.jogadores:
            respostas = [p.strip() for p in message.content.split(",")]
            jogo.respostas_rodada[message.author] = respostas
            await message.channel.send("✅ Respostas registradas com sucesso!")

        await bot.process_commands(message)

    await jogo.inicie_jogo()
    del jogos_ativos[ctx.guild.id]

@bot.command()
async def entrar(ctx):
    if ctx.guild.id in jogos_ativos:
        jogo = jogos_ativos[ctx.guild.id]
        if ctx.author not in jogo.jogadores:
            jogo.jogadores.append(ctx.author)
            await ctx.send(f"✅ {ctx.author.mention} entrou na partida!")
        else:
            await ctx.send("Você já está na partida!")

# Coloque o Token do seu Bot do Discord abaixo
bot.run("SEU_TOKEN_AQUI")

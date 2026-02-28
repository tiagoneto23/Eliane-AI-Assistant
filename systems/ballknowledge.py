from dotenv import load_dotenv
load_dotenv()  # 💡 Isto obriga o script a ler o seu .env
import argparse
import logging
import os
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

from core.database import get_db_client, get_db_source_name

logger = logging.getLogger(__name__)

DB_PATH = Path("data/ball_knowledge.db")

# =============================================================================
# DADOS — 400 THREADS × 4 DROPS
# Formato: (thread_id, position, category, content)
# position 1-3 = drops | position 4 = pergunta FIO
# =============================================================================

THREADS = [

    # =========================================================================
    # CATEGORIA 1: FORÇA_REAL — de onde vem a força genuína (threads 1-20)
    # =========================================================================

    (1, 1, "FORÇA_REAL", "Anteu era o lutador invencível da mitologia grega. Filho de Gaia, a terra. Cada vez que era derrubado, o contacto com o chão restaurava toda a sua força. Hércules só o venceu quando percebeu o segredo: levantou-o no ar e sufocou-o longe da terra-mãe."),
    (1, 2, "FORÇA_REAL", "Richard Feynman, físico Nobel, recusava calcular de cabeça quando podia usar papel e lápis. Dizia que pensar sem escrever era como tentar nadar sem água — o pensamento real precisa de uma superfície de atrito para existir."),
    (1, 3, "FORÇA_REAL", "Os monges zen chamam-lhe 'shoshin' — mente de principiante. O paradoxo: os mestres mais avançados são os que mantêm a curiosidade radical de quem não sabe nada. A força não está na acumulação — está no contacto constante com o não-saber."),
    (1, 4, "FORÇA_REAL", "🧵 FIO: Anteu, Feynman, os monges zen. O que têm em comum sobre de onde vem a força real?"),

    (2, 1, "FORÇA_REAL", "Os Vikings não tinham palavra para 'falhar'. Tinham 'prova'. Cada derrota era simplesmente mais informação sobre o mundo. A língua que usas para descrever os teus insucessos determina o que fazes a seguir."),
    (2, 2, "FORÇA_REAL", "O bambu japonês cresce apenas 25cm nos primeiros 4 anos. Passa esse tempo a desenvolver raízes que chegam a 18 metros de profundidade. No quinto ano cresce 25 metros em 6 semanas. O que parece estagnação pode ser fundação."),
    (2, 3, "FORÇA_REAL", "Mikhail Botvinnik, campeão mundial de xadrez dos anos 50, perdia propositadamente jogos de treino para se estudar sob pressão. Dizia que conhecer os teus padrões de colapso era mais valioso do que acumular vitórias."),
    (2, 4, "FORÇA_REAL", "🧵 FIO: Vikings, bambu, Botvinnik. O que é que os três ensinam sobre a relação entre tempo invisível e força visível?"),

    (3, 1, "FORÇA_REAL", "O músculo só cresce quando se rompe. O processo chama-se microtraumatismo — fibras musculares rasgam-se durante o esforço e recompõem-se mais espessas. O crescimento é literalmente construído a partir de dano controlado."),
    (3, 2, "FORÇA_REAL", "Friedrich Nietzsche passou os últimos 11 anos de vida em colapso mental. O pensamento que produziu antes disso — 'O que não me mata fortalece-me' — foi escrito durante uma fase de saúde pior do que a maioria das pessoas alguma vez experienciou."),
    (3, 3, "FORÇA_REAL", "Os Espartanos enviavam os adolescentes ao Krypteia — um período de sobrevivência sozinhos nas montanhas sem equipamento. Não para os endurecer pelo sofrimento, mas para descobrirem quem eram quando ninguém os via."),
    (3, 4, "FORÇA_REAL", "🧵 FIO: Músculos, Nietzsche, Espartanos. O que é que os três sugerem sobre a relação entre dano e construção de força?"),

    (4, 1, "FORÇA_REAL", "O Titanic afundou não porque o iceberg fosse demasiado grande — mas porque foi construído para transmitir confiança, não para resistir ao impacto. Os rebites do casco eram de ferro barato. A aparência de invencibilidade substituiu a invencibilidade real."),
    (4, 2, "FORÇA_REAL", "Marcus Aurelius era o homem mais poderoso do mundo e escrevia todos os dias para si próprio lembretes de que era mortal, falível, e que o poder era temporário. Não para se humilhar — para se manter enraizado."),
    (4, 3, "FORÇA_REAL", "Os Yakuza japoneses tradicionals faziam as suas tatuagens sem anestesia — não como ritual de dor, mas como prova pública de que conseguiam separar o que sentiam do que faziam. A tatuagem era um CV de autocontrolo."),
    (4, 4, "FORÇA_REAL", "🧵 FIO: Titanic, Aurélio, Yakuza. O que é que os três revelam sobre a diferença entre força real e a aparência de força?"),

    (5, 1, "FORÇA_REAL", "Os mergulhadores de pérolas do Japão — as Ama — treinam o pulmão durante anos para aguentar 2 minutos no fundo do mar. O treino não é intensidade extrema. É repetição diária de pausas controladas. A capacidade excepcional cresce de rotinas modestas."),
    (5, 2, "FORÇA_REAL", "Epictetus nasceu escravo. O seu dono partiu-lhe a perna para testar se ele gritaria. Não gritou. Disse apenas: 'Vais partir.' E quando partiu, disse: 'Eu disse-te.' A sua filosofia inteira — o Estoicismo — nasceu desse momento."),
    (5, 3, "FORÇA_REAL", "O coração humano bate 3 biliões de vezes numa vida. Nunca descansa completamente — entre cada batida há uma fração de segundo de repouso que é o que o mantém a funcionar durante décadas. A força sustentada tem intervalos invisíveis embutidos."),
    (5, 4, "FORÇA_REAL", "🧵 FIO: Ama, Epictetus, coração. O que é que os três ensinam sobre o que sustenta a força ao longo do tempo?"),

    (6, 1, "FORÇA_REAL", "Os Gurkhas do Nepal — os soldados mais temidos do exército britânico — têm um ritual antes de combate: cada soldado considera-se já morto. A batalha torna-se simplesmente a execução do que já decidiu. O medo desaparece porque o resultado já foi aceite."),
    (6, 2, "FORÇA_REAL", "Nas florestas tropicais, as árvores mais altas têm as raízes mais superficiais — são sustentadas por uma rede subterrânea de fungos que conecta todos os organismos da floresta. A força da árvore individual é inseparável da rede que não vês."),
    (6, 3, "FORÇA_REAL", "Séneca escrevia cartas a Lucílio sobre a morte com a regularidade de quem escreve sobre o tempo. Não como obsessão mórbida — como prática de clareza. Quando sabes que tudo acaba, cada escolha tem peso real."),
    (6, 4, "FORÇA_REAL", "🧵 FIO: Gurkhas, floresta, Séneca. O que é que os três sugerem sobre o papel da aceitação na construção da força?"),

    (7, 1, "FORÇA_REAL", "Os construtores da Catedral de Notre-Dame de Paris sabiam que não viveriam para ver o resultado. Trabalhavam para netos que ainda não tinham nascido. A força de continuar sem recompensa imediata é uma capacidade que a modernidade está a perder."),
    (7, 2, "FORÇA_REAL", "O osso humano é mais resistente que o betão por centímetro quadrado — mas só se for usado. Osso que não carrega peso perde densidade. A resistência física e a resistência psicológica têm isto em comum: deterioram-se sem uso."),
    (7, 3, "FORÇA_REAL", "Mahatma Gandhi foi expulso de um comboio de primeira classe na África do Sul. Passou a noite inteira numa estação de comboios fria a decidir se voltava para a Índia ou ficava. Ficou. Aquela noite foi o nascimento do movimento que libertou um país."),
    (7, 4, "FORÇA_REAL", "🧵 FIO: Notre-Dame, osso, Gandhi. O que é que os três revelam sobre a relação entre uso, tempo e força duradoura?"),

    (8, 1, "FORÇA_REAL", "A luta sumo japonesa tem uma regra estranha: o lutador mais pesado perde pontos se empurrar o adversário para fora do círculo usando apenas massa. Só conta a técnica. Força bruta sem forma é punida pelo próprio sistema."),
    (8, 2, "FORÇA_REAL", "O filósofo Simone Weil — com saúde frágil, corpo pequeno — recusou comer mais do que a ração dos soldados franceses durante a guerra. Não como sacrifício simbólico — como recusa de ser forte às custas de outros. A força com ética tem limites voluntários."),
    (8, 3, "FORÇA_REAL", "Os polvos regeneram tentáculos perdidos. O processo leva semanas e é metabolicamente caro — o polvo fica mais lento e vulnerável durante a regeneração. Crescer de volta exige um período deliberado de fraqueza."),
    (8, 4, "FORÇA_REAL", "🧵 FIO: Sumo, Weil, polvo. O que é que os três revelam sobre os limites necessários da força?"),

    (9, 1, "FORÇA_REAL", "No treino militar israelita, os recrutas carregam os feridos às costas durante marchas longas — não para desenvolver força física, mas para desenvolver a recusa de abandonar. A lição não é sobre músculos; é sobre quem escolhes ser quando o caminho fica difícil."),
    (9, 2, "FORÇA_REAL", "A teia de aranha aguenta 4 vezes mais impacto que o kevlar do mesmo peso. O segredo é a viscosidade — quando um fio parte, absorve energia em vez de a transmitir. A força da teia está na capacidade de ceder localmenete sem colapsar globalmente."),
    (9, 3, "FORÇA_REAL", "João Vieira, o atleta português de marcha atlética, competiu com uma fractura de fadiga durante os Jogos Olímpicos de 2016. Não parou porque, disse depois, 'o corpo dói mas o que dói mais é parar e saber que poderias ter continuado'."),
    (9, 4, "FORÇA_REAL", "🧵 FIO: Exército israelita, teia de aranha, João Vieira. O que é que os três revelam sobre a relação entre ceder e resistir?"),

    (10, 1, "FORÇA_REAL", "Os ferreiros medievais dobravam o aço mil vezes não para purificá-lo, mas para alinhar as moléculas em camadas alternadas de dureza e flexibilidade. Uma espada demasiado dura parte; uma demasiado flexível dobra. A mestria é a calibração entre os dois extremos."),
    (10, 2, "FORÇA_REAL", "Harriet Tubman sofreu uma lesão cerebral grave em criança. Como resultado, adormecia sem aviso — mesmo em fuga com escravos. Aprendeu a usar esses intervalos inconscientes como momentos de escuta. O que a limitava tornou-se parte da sua metodologia."),
    (10, 3, "FORÇA_REAL", "Em física, a 'força' mais poderosa do universo — a força nuclear forte — actua apenas a distâncias subatómicas. Invisível à escala humana, é o que mantém cada átomo de cada coisa que existe colado. A força mais real pode ser a que nunca vês."),
    (10, 4, "FORÇA_REAL", "🧵 FIO: Ferreiro, Tubman, física nuclear. O que é que os três sugerem sobre onde reside a força mais duradoura?"),

    (11, 1, "FORÇA_REAL", "Os pugilistas profissionais treinam especificamente para absorver golpes — não para os evitar, mas para neutralizar o impacto no momento. Aprende-se a mover-se com o golpe em vez de contra ele. Resistência não é rigidez."),
    (11, 2, "FORÇA_REAL", "A memória muscular não existe nos músculos — existe no cerebelo. O que chamamos de força automática é neural. O treino físico é, em última análise, treino cerebral. Não treinas o corpo; treinas o sistema que comanda o corpo."),
    (11, 3, "FORÇA_REAL", "Confúcio ensinou durante décadas sem que os seus ensinamentos fossem codificados. Só depois da sua morte é que os discípulos escreveram as Analectas. A força do pensamento que não precisa de publicidade para persistir é diferente da força que perece sem audiência."),
    (11, 4, "FORÇA_REAL", "🧵 FIO: Pugilismo, cerebelo, Confúcio. O que é que os três revelam sobre onde a força realmente reside?"),

    (12, 1, "FORÇA_REAL", "Os astronautas perdem 1-2% de massa óssea por mês em microgravidade. Treinam 2 horas por dia apenas para manter o que têm. Em ambiente sem resistência, a força não se mantém — colapsa activamente. A resistência não é o inimigo; é o requisito."),
    (12, 2, "FORÇA_REAL", "Durante a Batalha de Termópilas, os 300 Espartanos sabiam que iam morrer. Continuaram porque o objetivo não era sobreviver — era dar tempo para que a Grécia se reorganizasse. Força sem ego é possível quando o propósito é maior do que a tua continuidade."),
    (12, 3, "FORÇA_REAL", "O envelhecimento humano começa aos 25 anos biologicamente. Os atletas que treinam depois dos 60 têm mitocôndrias idênticas às de pessoas de 30. A força não é patrimônio da juventude; é propriedade da intenção."),
    (12, 4, "FORÇA_REAL", "🧵 FIO: Astronautas, Termópilas, mitocôndrias. O que é que os três ensinam sobre a relação entre resistência e manutenção da força?"),

    (13, 1, "FORÇA_REAL", "O nó de iate mais seguro não é o mais apertado — é o que distribui a tensão uniformemente por vários pontos de contacto. O ponto mais forte de uma corrente não é o elo mais duro, mas a arquitectura que impede que qualquer elo carregue tudo sozinho."),
    (13, 2, "FORÇA_REAL", "Malala Yousafzai sobreviveu a um tiro na cabeça e voltou ao activismo em menos de um ano. Quando lhe perguntaram onde foi buscar coragem, respondeu: 'Aprendi com as mulheres que ficaram caladas.' A força pode nascer do que recusas ser."),
    (13, 3, "FORÇA_REAL", "A trave olímpica de ginástica tem 10 centímetros de largura. As ginastas treinam nela às escuras para que o equilíbrio migre dos olhos para a propriocepção — o sentido interno de onde está o corpo no espaço. Força sem visão externa."),
    (13, 4, "FORÇA_REAL", "🧵 FIO: Nó de iate, Malala, trave às escuras. O que é que os três revelam sobre onde mora a estabilidade real?"),

    (14, 1, "FORÇA_REAL", "Os leões descansam 20 horas por dia. Quando caçam, entregam-se completamente. A força máxima requer períodos de inactividade máxima — não como preguiça, mas como recarga deliberada. A cultura de produtividade contínua viola este princípio biológico."),
    (14, 2, "FORÇA_REAL", "Dostoiévski escreveu 'O Idiota' sob pressão financeira extrema, com epilepsia, numa única semana. A pressão não destruiu a criatividade — canalizou-a. Algumas obras-primas existem porque o conforto não estava disponível."),
    (14, 3, "FORÇA_REAL", "No Judo, a técnica 'Ju' — 'suavidade' — é o princípio fundador: usar a força do adversário contra ele. O judoca mais forte tecnicamente é frequentemente o mais relaxado fisicamente. Tensão desnecessária é desperdício, não força."),
    (14, 4, "FORÇA_REAL", "🧵 FIO: Leão, Dostoiévski, Judo. O que é que os três sugerem sobre a relação entre repouso, pressão e força eficiente?"),

    (15, 1, "FORÇA_REAL", "O coração de uma baleia azul bate 4 vezes por minuto. O de um colibrí, 1200. Ambos vivem as suas vidas à velocidade certa para os seus sistemas. Força não é velocidade universal — é a velocidade correcta para a escala em que operas."),
    (15, 2, "FORÇA_REAL", "Sócrates foi condenado à morte e recusou fugir quando tinha oportunidade. Disse que fugir seria negar tudo o que tinha ensinado sobre honrar as leis da cidade. Morreu coerente. A maior força é a que não pede excepções para si própria."),
    (15, 3, "FORÇA_REAL", "Os veleiros modernos são mais rápidos contra o vento do que a favor dele — pela física da vela como asa, que gera sustentação. O obstáculo, quando abordado correctamente, torna-se propulsão. Ryan Holiday escreveu um livro inteiro sobre isto."),
    (15, 4, "FORÇA_REAL", "🧵 FIO: Baleia vs colibrí, Sócrates, veleiro. O que é que os três revelam sobre a força que emerge da aceitação das condições reais?"),

    (16, 1, "FORÇA_REAL", "Os vikings berserkers entravam em batalha num estado alterado de consciência que lhes eliminava o medo e a dor. Os historiadores debatem a causa — possível ingestão de cogumelos alucinogéneos. O ponto: a força máxima pode requerer a suspensão temporária da consciência normal."),
    (16, 2, "FORÇA_REAL", "O neurocientista António Damásio descobriu que pacientes com dano na área emocional do cérebro ficam paralisados em decisões simples. Sem sentir, não conseguem escolher. A emoção não é o oposto da força racional — é o seu combustível."),
    (16, 3, "FORÇA_REAL", "A Muralha da China foi construída ao longo de 2000 anos por dezenas de dinastias diferentes, cada uma acrescentando a sua secção. Nenhum imperador viveu para ver o resultado final. A força de um projecto civilizacional é incompatível com o ego individual."),
    (16, 4, "FORÇA_REAL", "🧵 FIO: Berserkers, Damásio, Muralha da China. O que é que os três revelam sobre a relação entre consciência, emoção e força?"),

    (17, 1, "FORÇA_REAL", "No xadrez, o 'zugzwang' é a posição em que qualquer movimento que faças piora a tua situação. O jogador mais forte não evita chegar ao zugzwang — aprende a colocar o adversário lá. Força estratégica é criar condições, não reagir a elas."),
    (17, 2, "FORÇA_REAL", "Florence Nightingale transformou os hospitais de guerra não com medicina — com estatística. Criou gráficos de dados pioneiros para convencer políticos de que mais soldados morriam de infecções evitáveis do que de feridas. Transformou dados em força política."),
    (17, 3, "FORÇA_REAL", "O peixe arqueiro dispara jatos de água com precisão cirúrgica para derrubar insectos de galhos acima do nível da água — compensando automaticamente a refracção óptica. Uma força específica e impraticável para 99% dos seres vivos é, para ele, sobrevivência total."),
    (17, 4, "FORÇA_REAL", "🧵 FIO: Zugzwang, Nightingale, peixe arqueiro. O que é que os três revelam sobre a força que emerge de capacidades específicas bem aplicadas?"),

    (18, 1, "FORÇA_REAL", "Os alpinistas experientes não atacam o cume directamente — fazem 'rotações de aclimatização', subindo e descendo várias vezes antes do assalto final. Cada descida parece regressão. É preparação invisível para o que vem a seguir."),
    (18, 2, "FORÇA_REAL", "Frida Kahlo pintou a maior parte das suas obras deitada, com um espelho no tecto da cama, durante recuperações de inúmeras cirurgias. A limitação física definiu a perspectiva única da sua arte. A restrição tornou-se identidade criativa."),
    (18, 3, "FORÇA_REAL", "Em termodinâmica, a entropia — a tendência para a desordem — é inevitável em sistemas fechados. Os sistemas vivos resistem à entropia importando energia do exterior. A força de um ser vivo é, literalmente, a sua capacidade de combater a tendência natural do universo para o caos."),
    (18, 4, "FORÇA_REAL", "🧵 FIO: Alpinistas, Kahlo, entropia. O que é que os três revelam sobre a força que emerge de trabalhar com as condições em vez de as ignorar?"),

    (19, 1, "FORÇA_REAL", "Os Maori da Nova Zelândia realizam o Haka antes do combate. Não é intimidação do adversário — é ativação do próprio guerreiro. O ritual físico intenso muda a bioquímica: aumenta testosterona, diminui cortisol. A preparação não é mental; é corporal."),
    (19, 2, "FORÇA_REAL", "O tronco das sequoias gigantes da Califórnia tem uma casca de 60 cm de espessura que não arde — o fogo passa por baixo e não sobe. As sequoias sobrevivem a incêndios que destroem tudo à sua volta não por evitar o fogo, mas por ter uma arquitectura desenhada para ele."),
    (19, 3, "FORÇA_REAL", "Viktor Frankl, sobrevivente de Auschwitz, observou que os prisioneiros que sobreviviam psicologicamente mantinham uma coisa: a capacidade de imaginar um futuro. Não optimismo — imaginação estruturada. A força psicológica extrema pode ser uma prática de construção de futuro."),
    (19, 4, "FORÇA_REAL", "🧵 FIO: Haka, sequoia, Frankl. O que é que os três revelam sobre a relação entre preparação e sobrevivência?"),

    (20, 1, "FORÇA_REAL", "Os corredores quenianos do vale do Rift dominam as maratonas mundiais há décadas. Os investigadores encontraram um factor inesperado: cresceram a correr descalços em altitude, desenvolvendo tendões e padrões de movimento impossíveis de replicar em adultos com sapatilhas. A força nasce de condições que não consegues comprar."),
    (20, 2, "FORÇA_REAL", "William Kamkwamba, do Malawi, construiu um moinho de vento aos 14 anos com partes de bicicletas velhas e livros da biblioteca local, sem electricidade em casa. Levou electricidade à sua aldeia. A força criativa não requere recursos — requer recusa de aceitar os limites como permanentes."),
    (20, 3, "FORÇA_REAL", "A pedra-pomes flutua na água apesar de ser pedra. A sua força — leveza com textura abrasiva — vem de ser maioritariamente espaço vazio. O vazio não é ausência de força; pode ser a arquitectura da força."),
    (20, 4, "FORÇA_REAL", "🧵 FIO: Corredores quenianos, Kamkwamba, pedra-pomes. O que é que os três revelam sobre a força que emerge de condições que o dinheiro não compra?"),

    # =========================================================================
    # CATEGORIA 2: DESEJO_ESPELHADO — desejos que não são teus (threads 21-40)
    # =========================================================================

    (21, 1, "DESEJO_ESPELHADO", "René Girard passou 40 anos a estudar a violência humana e chegou a uma conclusão perturbadora: a maioria dos conflitos humanos — guerras, rivalidades, ciúmes — nasce não de necessidades reais, mas de desejo imitativo. Queremos o que os outros querem, não porque precisamos, mas porque eles querem."),
    (21, 2, "DESEJO_ESPELHADO", "Os algoritmos das redes sociais não mostram o que gostas — mostram o que as pessoas parecidas contigo gostam. Estás a consumir um espelho do teu grupo, não as tuas preferências genuínas. A tua 'identidade online' pode ser estatística, não personalidade."),
    (21, 3, "DESEJO_ESPELHADO", "Thorstein Veblen inventou o conceito de 'consumo conspícuo' em 1899 observando os ricos americanos. Compravam coisas caras não pelo valor funcional, mas para sinalizar status. O que é espantoso: identificou o padrão em aristocratas medievais, tribos africanas e executivos modernos. É trans-histórico e trans-cultural."),
    (21, 4, "DESEJO_ESPELHADO", "🧵 FIO: Girard, algoritmos, Veblen. O que é que os três revelam sobre a origem real dos teus desejos actuais?"),

    (22, 1, "DESEJO_ESPELHADO", "O experimento de Stanley Milgram mostrou que 65% das pessoas continuavam a dar choques eléctricos a estranhos quando uma figura de autoridade mandava continuar. Não eram monstros — eram pessoas normais a seguir scripts sociais. O que achamos que escolhemos pode ser obediência automática."),
    (22, 2, "DESEJO_ESPELHADO", "Os publicistas da década de 1920 descobriram que vender cigarros a mulheres era difícil — era tabu social. Edward Bernays ligou os cigarros ao movimento de emancipação feminina, chamou-lhes 'tochas da liberdade'. As vendas explodiram. Um produto de dependência foi vendido como símbolo de libertação."),
    (22, 3, "DESEJO_ESPELHADO", "O monge budista Ajahn Chah ensinava através de perguntas: 'Quem está a querer isso?' Não como filosofia abstracta — como prática diária. Quando sentes um desejo intenso, perguntar 'de quem é este desejo?' interrompe o automatismo."),
    (22, 4, "DESEJO_ESPELHADO", "🧵 FIO: Milgram, Bernays, Ajahn Chah. O que é que os três revelam sobre até que ponto as tuas escolhas são realmente tuas?"),

    (23, 1, "DESEJO_ESPELHADO", "O efeito IKEA: as pessoas atribuem mais valor a produtos que montaram elas próprias do que a produtos idênticos pré-montados. O esforço investido cria apego irracional. Podes estar a defender uma ideia não porque é boa, mas porque investiste tempo a construí-la."),
    (23, 2, "DESEJO_ESPELHADO", "Os monges tibetanos constroem mandalas de areia elaboradas durante semanas — e destroem-nas quando estão completas. O objectivo não é a obra; é a prática de não apego ao produto do esforço. Criar sem possuir o que criaste."),
    (23, 3, "DESEJO_ESPELHADO", "Charles Darwin adiou 20 anos a publicar 'A Origem das Espécies'. Só publicou quando soube que Alfred Russel Wallace estava a chegar à mesma conclusão. O mundo perdeu 20 anos de ciência porque Darwin estava mais apegado à ideia do que ao impacto dela."),
    (23, 4, "DESEJO_ESPELHADO", "🧵 FIO: Efeito IKEA, mandalas tibetanas, Darwin. O que é que os três revelam sobre a relação entre esforço, apego e distorção de valor?"),

    (24, 1, "DESEJO_ESPELHADO", "O experimento do marshmallow de Walter Mischel não era sobre autocontrolo — era sobre confiança. As crianças que esperavam vinham de ambientes onde os adultos cumpriam promessas. As que não esperavam tinham aprendido que o futuro é incerto. O que chamamos de impulsividade pode ser racionalidade adaptada."),
    (24, 2, "DESEJO_ESPELHADO", "A industria do casamento moderna foi em grande parte inventada por uma campanha de marketing da De Beers em 1947: 'A Diamond is Forever'. Antes disso, anéis de diamante para noivados eram raros. O desejo que parece o mais íntimo e pessoal pode ter uma data de nascimento no marketing."),
    (24, 3, "DESEJO_ESPELHADO", "Epictetus dizia que a origem de todo o sofrimento humano é simples: confundir o que está no nosso controlo com o que não está. Desejar reconhecimento de outros, sucesso externo, permanência — é desejar o que nunca poderás controlar completamente."),
    (24, 4, "DESEJO_ESPELHADO", "🧵 FIO: Marshmallow, diamantes, Epictetus. O que é que os três revelam sobre os desejos que persegues que podem não ser teus?"),

    (25, 1, "DESEJO_ESPELHADO", "A 'Síndrome do Impostor' afecta mais frequentemente pessoas altamente competentes do que pessoas medíocres. Os mais capazes vêem com mais clareza o gap entre o que sabem e o que há por saber. O que se sente como fraqueza pode ser sinal de profundidade real."),
    (25, 2, "DESEJO_ESPELHADO", "Diógenes de Sínope vivia num barril, rejeitava posses e insultava reis. Mas quando Alexandre o Grande foi falar com ele e perguntou o que desejava, Diógenes respondeu: 'Que te afastes — estás a tapar-me o sol.' O homem sem desejos tinha o poder de rejeitar o poder."),
    (25, 3, "DESEJO_ESPELHADO", "A investigação sobre felicidade de Daniel Kahneman separou dois selves: o 'eu experienciador' — que sente no momento — e o 'eu narrador' — que conta a história depois. Optimizamos as nossas vidas para o narrador, não para o experienciador. Trabalhamos para ter histórias boas, não experiências boas."),
    (25, 4, "DESEJO_ESPELHADO", "🧵 FIO: Impostor, Diógenes, Kahneman. O que é que os três revelam sobre a diferença entre o que desejas e o que realmente te satisfaz?"),

    (26, 1, "DESEJO_ESPELHADO", "No Japão existe o conceito de 'satori' — iluminação repentina — mas os mestres zen avisam que muitos discípulos experienciam 'makyo': visões e sensações intensas durante a meditação que parecem iluminação mas são apenas o ego a tentar manter relevância. O desejo de crescimento espiritual pode ser outra forma de ego."),
    (26, 2, "DESEJO_ESPELHADO", "A indústria do fitness vende o 'corpo ideal' que muda a cada década. Nos anos 80 era musculado, nos anos 90 era magro, nos anos 2000 era tonificado, hoje é 'saudável'. O objectivo move-se exactamente rápido o suficiente para que nunca o alcances. O desejo é o produto."),
    (26, 3, "DESEJO_ESPELHADO", "Laozi no Tao Te Ching: 'Ao conhecer os outros tens sabedoria. Ao conhecer-te a ti próprio tens iluminação. Ao dominar os outros tens força. Ao dominar-te a ti próprio tens poder real.' A hierarquia inverte o que a maioria persegue."),
    (26, 4, "DESEJO_ESPELHADO", "🧵 FIO: Makyo zen, indústria fitness, Laozi. O que é que os três revelam sobre os sistemas que lucram com os teus desejos de melhoria?"),

    (27, 1, "DESEJO_ESPELHADO", "O experimento de Salomon Asch: participantes individuais respondiam correctamente a perguntas simples de percepção visual em 99% dos casos. Quando colocados em grupos onde actores davam respostas erradas, 75% dos participantes concordavam com a resposta errada pelo menos uma vez. Vemos o que o grupo nos diz para ver."),
    (27, 2, "DESEJO_ESPELHADO", "Hannah Arendt cunhou 'a banalidade do mal' ao cobrir o julgamento de Eichmann — o arquitecto do Holocausto. Não era um monstro; era um burocrata medíocre que simplesmente nunca parou para pensar. A maldade mais comum não vem de intenção — vem de ausência de pensamento."),
    (27, 3, "DESEJO_ESPELHADO", "O 'Fear of Missing Out' foi cunhado em 2004, mas o fenómeno é descrito em 1611 por Robert Burton no 'Anatomy of Melancholy'. A ansiedade de que os outros estão a ter experiências melhores é uma constante humana — as redes sociais apenas industrializaram-na."),
    (27, 4, "DESEJO_ESPELHADO", "🧵 FIO: Asch, Arendt, FOMO histórico. O que é que os três revelam sobre o papel da ausência de pensamento na formação dos teus desejos?"),

    (28, 1, "DESEJO_ESPELHADO", "O 'hedonic treadmill' — a adaptação hedónica — é um dos achados mais robustos em psicologia positiva: os humanos retornam ao seu nível base de felicidade semanas após eventos positivos ou negativos grandes. O carro novo satisfaz durante 3 semanas. A promoção, 6. O que persegues como solução raramente resolve o que pensas."),
    (28, 2, "DESEJO_ESPELHADO", "Leon Festinger inventou a teoria da 'dissonância cognitiva' ao estudar uma seita que previa o fim do mundo. Quando o fim não chegou, os membros não abandonaram a crença — redobraram o proselitismo. O cérebro prefere distorcer a realidade a admitir que investiu em algo errado."),
    (28, 3, "DESEJO_ESPELHADO", "O Bhagavad Gita tem uma instrução central: age sem apego ao resultado da acção. Não como passividade — como libertação. Fazer o que deve ser feito porque deve ser feito, não pelo que esperas receber. É talvez o conselho mais difícil de seguir da literatura mundial."),
    (28, 4, "DESEJO_ESPELHADO", "🧵 FIO: Hedonic treadmill, dissonância, Bhagavad Gita. O que é que os três revelam sobre por que os teus objectivos raramente te dão o que imaginas?"),

    (29, 1, "DESEJO_ESPELHADO", "A palavra 'sucesso' tem a mesma raiz latina que 'sucessão' — o que vem a seguir. Historicamente não era um estado, era um processo. A ideia de 'alcançar o sucesso' como destino final é uma invenção relativamente recente que transforma um verbo numa prisão."),
    (29, 2, "DESEJO_ESPELHADO", "Os Amish têm as maiores taxas de felicidade auto-reportada dos EUA. Não têm televisão, telemóveis, ou acesso às referências de comparação social externas. Sem saber o que os outros têm, o que tens parece suficiente. A comparação pode ser o único problema."),
    (29, 3, "DESEJO_ESPELHADO", "Wittgenstein nasceu numa das famílias mais ricas da Áustria, estudou em Cambridge, e voluntariamente doou toda a sua herança para artistas e escritores. Dizia que o dinheiro o distraía do único trabalho que importava: pensar com clareza. O que abandonas diz mais sobre ti do que o que acumulas."),
    (29, 4, "DESEJO_ESPELHADO", "🧵 FIO: Etimologia do sucesso, Amish, Wittgenstein. O que é que os três revelam sobre a construção cultural dos teus objectivos?"),

    (30, 1, "DESEJO_ESPELHADO", "O experimento de Stan Milgram sobre obediência teve uma segunda parte menos conhecida: quando dois 'professores' estavam na sala e um recusava dar choques, a taxa de obediência caía de 65% para 10%. Um único acto de resistência visível altera o que o grupo considera possível."),
    (30, 2, "DESEJO_ESPELHADO", "A 'Janela de Overton' é o conceito político de que em cada momento histórico há um espectro estreito de ideias consideradas aceitáveis. Posições fora dessa janela parecem radicais ou absurdas. A janela move-se — o que era radical há 20 anos é mainstream hoje. Os teus valores 'próprios' têm uma data de validade histórica."),
    (30, 3, "DESEJO_ESPELHADO", "Buda deixou uma vida de riqueza e prazer aos 29 anos não por ascetismo — por insatisfação. A tradição conta que ao ver pela primeira vez a doença, a velhice e a morte, percebeu que toda a sua vida tinha sido construída para não pensar nessas coisas. O conforto pode ser uma conspiração de anestesia."),
    (30, 4, "DESEJO_ESPELHADO", "🧵 FIO: Milgram segunda fase, Janela de Overton, Buda. O que é que os três revelam sobre como o ambiente molda o que consideras desejável?"),

    (31, 1, "DESEJO_ESPELHADO", "A publicidade moderna não vende produtos — vende identidades. Não compras um iPhone; compras pertença ao grupo de pessoas criativas e bem-sucedidas. Não compras Nike; compras a narrativa de que és um atleta. Cada compra é um voto numa versão de ti próprio."),
    (31, 2, "DESEJO_ESPELHADO", "Carl Jung chamou-lhe 'Sombra' — a parte da personalidade que recusas reconhecer em ti e projectas nos outros. O que mais te irrita nas outras pessoas é frequentemente o que mais rejeitas em ti próprio. O julgamento externo como espelho interno."),
    (31, 3, "DESEJO_ESPELHADO", "No Japão, 'kodawari' é a obsessão pelo detalhe que não é visível ao consumidor — o interior de uma caixa que nunca se abre, a face traseira de uma escultura encostada à parede. É o oposto do desejo de reconhecimento: fazer para a integridade do trabalho, não para o olhar do outro."),
    (31, 4, "DESEJO_ESPELHADO", "🧵 FIO: Publicidade de identidade, Jung, kodawari. O que é que os três revelam sobre para quem realmente fazes o que fazes?"),

    (32, 1, "DESEJO_ESPELHADO", "O efeito Zeigarnik: o cérebro recorda tarefas incompletas com mais intensidade do que tarefas concluídas. Os escritores de séries de TV exploram isso conscientemente — terminam episódios em cliffhangers para criar ansiedade de continuação. O que sentes como desejo de saber pode ser manipulação neurológica."),
    (32, 2, "DESEJO_ESPELHADO", "Simone de Beauvoir escreveu: 'Não se nasce mulher, torna-se mulher.' A observação é mais radical do que parece: grande parte do que vivemos como identidade inata é performance aprendida e depois esquecida como aprendizagem. O natural pode ser o mais profundamente cultural."),
    (32, 3, "DESEJO_ESPELHADO", "Os monges franciscanos medievais faziam um voto de pobreza voluntária num mundo onde a Igreja era a maior proprietária de terras da Europa. A sua pobreza era subversiva não como virtude privada, mas como crítica pública ao que a instituição acumulava."),
    (32, 4, "DESEJO_ESPELHADO", "🧵 FIO: Efeito Zeigarnik, Beauvoir, franciscanos. O que é que os três revelam sobre os mecanismos que criam os teus 'desejos espontâneos'?"),

    (33, 1, "DESEJO_ESPELHADO", "O experimento de Robert Cialdini sobre 'prova social': numa rua, quando um actor parava e olhava para o céu, poucos passantes paravam. Quando 5 actores faziam o mesmo, a maioria dos passantes parava e olhava. O que olhamos quando olhamos para cima?"),
    (33, 2, "DESEJO_ESPELHADO", "Fred Rogers — 'Mr. Rogers' — testificou perante o Congresso Americano em 1969 para salvar o orçamento da televisão pública. Citou a canção que dizia às crianças que eram especiais exactamente como eram. O senador que o ouvia — que tinha prometido cortar o orçamento — disse: 'Nunca pensei que mudaria de ideias mas mudei.' O desejo de aprovação pode mudar de direcção quando recebe genuinidade inesperada."),
    (33, 3, "DESEJO_ESPELHADO", "Em física quântica, o princípio da incerteza de Heisenberg: não podes medir simultaneamente a posição e o momento de uma partícula com precisão arbitrária. O acto de observar altera o que é observado. Aplicado ao comportamento humano: quando sabes que és observado, o que fazes deixa de ser o mesmo."),
    (33, 4, "DESEJO_ESPELHADO", "🧵 FIO: Cialdini, Mr. Rogers, Heisenberg. O que é que os três revelam sobre como o olhar dos outros transforma o que fazes e por quê?"),

    (34, 1, "DESEJO_ESPELHADO", "A distinção epicurista entre 'hedone' — prazer sensorial imediato — e 'ataraxia' — tranquilidade duradoura — é 2300 anos mais antiga que a psicologia positiva, mas descreve o mesmo conflito. Epicuro era contra o excesso não por moralismo, mas porque o excesso destrói a capacidade de sentir prazer. O vício é uma dívida de sensibilidade."),
    (34, 2, "DESEJO_ESPELHADO", "Os neurocientistas distinguem o sistema de 'wanting' — querer — do sistema de 'liking' — gostar. São circuitos diferentes. É possível querer intensamente algo de que não gostas quando o tens. A dopamina é o sistema de querer; a endorfina é o de gostar. Vives no loop do wanting sem sair."),
    (34, 3, "DESEJO_ESPELHADO", "A poeta Mary Oliver escreveu: 'What is it you plan to do with your one wild and precious life?' — mas a pergunta que ela fazia às suas alunas não era sobre planos. Era sobre atenção. O que reparas quando não tens obrigação de reparar em nada? Esse é o teu desejo genuíno."),
    (34, 4, "DESEJO_ESPELHADO", "🧵 FIO: Epicuro, dopamina vs endorfina, Mary Oliver. O que é que os três revelam sobre a diferença entre o que persegues e o que realmente te satisfaz?"),

    (35, 1, "DESEJO_ESPELHADO", "O 'luxo silencioso' — a tendência de marcas ultra-premium esconderem os seus logos — é o oposto do consumo conspícuo de Veblen. Mas é igualmente performativo: sinaliza que és tão rico que não precisas de sinalizar riqueza. A performance não desapareceu; sofisticou-se."),
    (35, 2, "DESEJO_ESPELHADO", "Platão descreveu o desejo como um cocheiro a controlar dois cavalos: um nobre e obediente, o outro selvagem e resistente. O trabalho do cocheiro não é eliminar o cavalo selvagem — é guiá-lo. A negação do desejo cria pressão. A gestão do desejo cria movimento."),
    (35, 3, "DESEJO_ESPELHADO", "O etnólogo Marshall Sahlins estudou sociedades de caçadores-recolectores e descobriu que trabalhavam apenas 3-4 horas por dia. Tinham o que precisavam e paravam. Chamou-lhes 'a primeira sociedade de abundância'. Abundância não é ter mais — é desejar apenas o que tens."),
    (35, 4, "DESEJO_ESPELHADO", "🧵 FIO: Luxo silencioso, Platão, Sahlins. O que é que os três revelam sobre as diferentes formas como geres e exibes os teus desejos?"),

    (36, 1, "DESEJO_ESPELHADO", "O efeito 'Ben Franklin': Franklin pedia emprestados livros aos seus adversários políticos. Descobriu que depois de fazerem um favor, esses adversários tornavam-se mais amigáveis. A lógica cognitiva: 'Se fiz um favor a esta pessoa, devo gostar dela.' O comportamento cria a atitude, não o contrário."),
    (36, 2, "DESEJO_ESPELHADO", "O filósofo Alan Watts descrevia o desejo de aprovação como 'the backwards law': quanto mais persegues aprovação, mais a afastas; quanto mais demonstras indiferença real, mais ela vem naturalmente. Não como estratégia — porque a indiferença estratégica ainda é dependência disfarçada."),
    (36, 3, "DESEJO_ESPELHADO", "Os Inuit tradicionais não tinham conceito de propriedade individual de animais de caça. Matar um animal abria automaticamente o direito da aldeia inteira ao festim. A abundância era distribuída porque acumular era física e logisticamente impossível. A generosidade pode ser o resultado de um sistema, não de virtude."),
    (36, 4, "DESEJO_ESPELHADO", "🧵 FIO: Ben Franklin, Watts, Inuit. O que é que os três revelam sobre como o comportamento e o sistema moldam aquilo que acreditas desejar livremente?"),

    (37, 1, "DESEJO_ESPELHADO", "O fenómeno 'keeping up with the Joneses' — comparação ascendente de consumo — foi estudado e tem um custo mensurável em horas de trabalho extra. As pessoas trabalham mais não para ter o que precisam, mas para não ficar atrás dos vizinhos. A competição substitui o propósito como motor."),
    (37, 2, "DESEJO_ESPELHADO", "Immanuel Kant propôs o 'imperativo categórico': age apenas segundo aquela máxima que possas querer que se tornasse lei universal. É um teste de desejo: seria bom que toda a gente desejasse e agisse como tu? A maioria dos desejos privados não sobrevive ao teste."),
    (37, 3, "DESEJO_ESPELHADO", "As crianças que crescem num segundo idioma são melhores a suprimir respostas automáticas — o cérebro bilíngue pratica constantemente inibir uma língua enquanto usa a outra. Crescer com alternativas visíveis cria capacidade de questionar o automático. O monolíngue cultural não questiona o que nunca viu alternativa."),
    (37, 4, "DESEJO_ESPELHADO", "🧵 FIO: Joneses, Kant, bilingüismo. O que é que os três revelam sobre os mecanismos que impedem de questionar o que desejas?"),

    (38, 1, "DESEJO_ESPELHADO", "O Stoico Crisipo ensinava que as emoções não são involuntárias — são julgamentos. Quando sentes raiva, estás a julgar que algo injusto aconteceu. Quando sentes medo, estás a julgar que algo mau está por vir. Mudar o julgamento muda a emoção. O desejo é o julgamento de que algo bom está disponível."),
    (38, 2, "DESEJO_ESPELHADO", "Na publicidade, o 'aspirational gap' é a distância calculada entre quem és e quem o produto promete que podes ser. Demasiado pequena — sem motivação. Demasiado grande — sem credibilidade. O marketing de elite mantém o gap perfectamente calibrado para nunca se fechar."),
    (38, 3, "DESEJO_ESPELHADO", "Zhuangzi sonhou que era uma borboleta. Ao acordar perguntou: sou um homem que sonhou ser borboleta, ou uma borboleta que sonha ser homem? Não como questão de identidade — como questão de assumir que o estado actual é real e o outro é sonho. O que chamas de 'o teu eu real'?"),
    (38, 4, "DESEJO_ESPELHADO", "🧵 FIO: Crisipo, aspirational gap, Zhuangzi. O que é que os três revelam sobre quem cria os julgamentos que produzem os teus desejos?"),

    (39, 1, "DESEJO_ESPELHADO", "Os estudos de Dan Ariely sobre 'preços âncora': o primeiro número que vês num negócio ancora toda a tua avaliação subsequente, mesmo quando sabes que é arbitrário. O teu julgamento de 'valor justo' é uma memória de um número que alguém escolheu por ti."),
    (39, 2, "DESEJO_ESPELHADO", "Os Estoicos praticavam 'premeditatio malorum' — antecipar o pior cenário possível. Não por pessimismo, mas para verificar se o que desejavam era realmente desejável quando o contexto mudava. Um desejo que não sobrevive à antecipação do fracasso não é desejo — é ansiedade."),
    (39, 3, "DESEJO_ESPELHADO", "O linguista Benjamin Lee Whorf propôs que a língua que falas determina o que podes pensar. Os Hopi não tinham tempo verbal — tinham uma linguagem do fluxo e da manifestação. Não é claro que a teoria seja correcta, mas a pergunta é válida: que pensamentos a tua língua torna impossíveis?"),
    (39, 4, "DESEJO_ESPELHADO", "🧵 FIO: Ariely, premeditatio malorum, Whorf. O que é que os três revelam sobre as estruturas invisíveis que definem o que consideras desejável?"),

    (40, 1, "DESEJO_ESPELHADO", "O neurocientista Robert Sapolsky descobriu que a antecipação da recompensa activa mais dopamina do que a recompensa em si. O cérebro humano está literalmente optimizado para o estado de perseguição, não para o de chegada. Seres que perseguem sobreviveram mais. Seres que chegavam ficavam."),
    (40, 2, "DESEJO_ESPELHADO", "George Orwell escreveu 'Homage to Catalonia' sobre a Guerra Civil Espanhola — onde lutou do lado dos anarquistas. Ficou chocado que os jornais britânicos reportassem exactamente o oposto do que vira. Aprendeu que a realidade mediada não é a realidade. O que sabes sobre o mundo foi seleccionado por alguém."),
    (40, 3, "DESEJO_ESPELHADO", "A 'meditação vipassana' pede que observes os pensamentos sem te identificares com eles. O objectivo não é parar de pensar — é perceber que os pensamentos aparecem e desaparecem sem que os invites. Se os pensamentos vêm sem convite, de quem são? Esta é a pergunta que a prática coloca."),
    (40, 4, "DESEJO_ESPELHADO", "🧵 FIO: Sapolsky, Orwell, vipassana. O que é que os três revelam sobre a diferença entre os teus desejos e o mecanismo que os produz?"),

    # =========================================================================
    # CATEGORIA 3: IDENTIDADE_FLUIDA — quem és realmente (threads 41-60)
    # =========================================================================

    (41, 1, "IDENTIDADE_FLUIDA", "O paradoxo do Navio de Teseu: se substituíres cada tábua de um navio uma a uma, quando está completamente reconstruído, é o mesmo navio? Os filósofos dividem-se. Aplicado ao corpo humano: 98% dos teus átomos são substituídos em menos de um ano. O que persiste?"),
    (41, 2, "IDENTIDADE_FLUIDA", "Em neurociência, o 'self' não tem localização no cérebro. É uma ilusão de coerência narrativa que o cérebro constrói continuamente para dar sentido a inputs díspares. Não tens um self — tens um processo que gera uma história de continuidade."),
    (41, 3, "IDENTIDADE_FLUIDA", "David Bowie mudou de persona radicalmente pelo menos 7 vezes ao longo da carreira. Quando lhe perguntavam qual era o 'real' Bowie, respondia que era a soma de todas as personas — e que a capacidade de as mudar era o que o mantinha artístico e vivo."),
    (41, 4, "IDENTIDADE_FLUIDA", "🧵 FIO: Navio de Teseu, neurociência do self, Bowie. O que é que os três revelam sobre o que realmente é a tua identidade?"),

    (42, 1, "IDENTIDADE_FLUIDA", "Os japoneses têm dois conceitos de self que não se traduzem facilmente: 'tatemae' — a face pública que mostras ao mundo — e 'honne' — os teus desejos e sentimentos reais. A cultura japonesa não vê isto como hipocrisia; vê como a gestão responsável dos contextos sociais. Qual dos dois és?"),
    (42, 2, "IDENTIDADE_FLUIDA", "William James, o pai da psicologia americana, distinguiu o 'I' — o self como processo experienciador — do 'Me' — o self como objecto de reflexão. Tornamo-nos o que reflexivamente pensamos que somos. A auto-imagem não descreve a identidade — cria-a."),
    (42, 3, "IDENTIDADE_FLUIDA", "Os Nuer do Sudão do Sul não têm substantivos para cor — têm apenas verbos de cor, que descrevem o processo de colorir ou reflexão de luz. Não dizem 'o céu é azul'; dizem 'o céu está a azulizar'. Para eles, as propriedades não existem — só existem processos. E se a identidade fosse um verbo?"),
    (42, 4, "IDENTIDADE_FLUIDA", "🧵 FIO: Tatemae/honne, William James, Nuer. O que é que os três revelam sobre se a identidade é uma coisa ou um processo?"),

    (43, 1, "IDENTIDADE_FLUIDA", "O efeito 'Dorian Gray digital': as tuas redes sociais criam um arquivo do quem eras. A tua identidade online envelhece em público enquanto tu continuas a mudar em privado. O passado persiste, o presente não. A dissonância entre o arquivo e a pessoa actual é uma fonte de ansiedade nova na história humana."),
    (43, 2, "IDENTIDADE_FLUIDA", "Heráclito: 'Não entras duas vezes no mesmo rio.' Não porque o rio muda — porque tu também mudas. O rio que entras na segunda vez tem água diferente, e tu tens átomos, memórias e padrões diferentes. A continuidade é uma história, não um facto."),
    (43, 3, "IDENTIDADE_FLUIDA", "Os actores de método profundos — Marlon Brando, Daniel Day-Lewis — descrevem períodos durante os quais não sabem onde a personagem termina e eles começam. O que parece perigoso é, na sua prática, prova de que a identidade tem fronteiras mais permeáveis do que assumimos."),
    (43, 4, "IDENTIDADE_FLUIDA", "🧵 FIO: Dorian Gray digital, Heráclito, actores de método. O que é que os três revelam sobre a estabilidade da tua identidade no tempo?"),

    (44, 1, "IDENTIDADE_FLUIDA", "A 'morte do autor' de Roland Barthes: uma vez que o texto existe, o que o autor pretendia não é mais relevante do que o que o leitor interpreta. Aplicado às relações: uma vez que agiste, a interpretação que o outro faz da tua acção é a realidade da relação. A tua intenção é irrelevante para os efeitos que produces."),
    (44, 2, "IDENTIDADE_FLUIDA", "Nas culturas de imigrantes, os filhos de primeira geração habitam dois mundos simultaneamente — a cultura familiar em casa, a cultura dominante na escola. Estudos mostram que essa dupla consciência produz empatia mais elevada e pensamento mais flexível. A identidade dividida como vantagem cognitiva."),
    (44, 3, "IDENTIDADE_FLUIDA", "O budismo tibetano tem práticas específicas para dissolver o apego ao self durante a meditação — não como aniquilação, mas como percepção de que o self é agregado, não substancial. O medo da morte diminui quando percebemos que não havia um 'eu' sólido a perder."),
    (44, 4, "IDENTIDADE_FLUIDA", "🧵 FIO: Barthes, imigrantes de primeira geração, budismo tibetano. O que é que os três revelam sobre quem 'decide' a tua identidade?"),

    (45, 1, "IDENTIDADE_FLUIDA", "Erik Erikson — que cunhou o termo 'crise de identidade' — ele próprio cresceu sem saber quem era o pai. Adoptou o nome 'Erikson', que literalmente significa 'filho de Erik' — inventou para si um pai. A teoria da identidade mais influente do século XX nasceu de alguém que literalmente construiu a sua."),
    (45, 2, "IDENTIDADE_FLUIDA", "Os pigmeus Aka do Congo ensinam os filhos a caçar ao lado dos pais desde os 3 anos — mas sem separar papéis de género. Rapazes e raparigas aprendem os mesmos skills. A sua identidade de género é mais fluida que a maioria das culturas industriais. O que imaginamos como 'natural' é frequentemente específico do contexto."),
    (45, 3, "IDENTIDADE_FLUIDA", "Fernando Pessoa viveu como pelo menos 72 heterónimos documentados — cada um com data de nascimento, biografia, e estilo literário próprios. Quando lhe perguntavam qual era o 'Fernando Pessoa real', ria. Dizia que era todos e nenhum. O maior poeta português foi um projecto de identidade múltipla."),
    (45, 4, "IDENTIDADE_FLUIDA", "🧵 FIO: Erikson, Aka, Pessoa. O que é que os três revelam sobre o grau em que a identidade é construção deliberada vs descoberta?"),

    (46, 1, "IDENTIDADE_FLUIDA", "A 'teoria do cesto': numa tribo do Kalahari, perguntaram a um ancião o que guardava no seu cesto. Ele respondeu: 'Os desejos que tenho mas que ainda não tomaram forma.' Quando lhe perguntaram se era aquilo que era o seu cesto, respondeu: 'Não sou o meu cesto. Sou o que é capaz de o carregar.'"),
    (46, 2, "IDENTIDADE_FLUIDA", "O filósofo Derek Parfit dedicou a vida a argumentar que a identidade pessoal ao longo do tempo é uma ilusão. No seu livro 'Reasons and Persons', conclui que perceber isso é libertador — se não há um self persistente, não há razão para o proteger excessivamente. A generosidade torna-se mais fácil."),
    (46, 3, "IDENTIDADE_FLUIDA", "O DNA contém cerca de 3 biliões de pares de bases — mas apenas 1.5% codificam proteínas activamente. O restante era chamado 'junk DNA'. Sabe-se agora que esse 'lixo' tem funções regulatórias essenciais. Grande parte do que és é o que ainda não percebeste que és."),
    (46, 4, "IDENTIDADE_FLUIDA", "🧵 FIO: Ancião do Kalahari, Parfit, junk DNA. O que é que os três revelam sobre as partes de ti que ainda não reconheceste como tuas?"),

    (47, 1, "IDENTIDADE_FLUIDA", "John Muir emigrou da Escócia para os EUA aos 11 anos e tornou-se o fundador do movimento ambientalista americano. Dizia que a sua identidade não era escocesa nem americana — era do mundo natural. Às vezes a identidade mais verdadeira é a que transcende a origem, não a que a perpetua."),
    (47, 2, "IDENTIDADE_FLUIDA", "A lingüista Deborah Tannen mostrou que o mesmo silêncio num grupo de conversa pode ser interpretado como respeito, hostilidade, reflexão ou distância — dependendo das normas culturais do observador. A identidade que projectas não é a que recebes. A percepção é colaborativa."),
    (47, 3, "IDENTIDADE_FLUIDA", "Os Yanomami da Amazónia têm um ritual em que o homem que vai ser chefe de aldeia é o único que não pode candidatar-se ao posto — só pode ser escolhido. A liderança que se auto-proclama é suspeita por definição. A identidade conferida pelos outros tem uma qualidade que a auto-proclamada nunca tem."),
    (47, 4, "IDENTIDADE_FLUIDA", "🧵 FIO: Muir, Tannen, Yanomami. O que é que os três revelam sobre quem 'define' a tua identidade — tu ou os outros?"),

    (48, 1, "IDENTIDADE_FLUIDA", "A 'teoria dos papéis' de Erving Goffman: a vida social é uma performance constante em que calibramos o que mostramos consoante a audiência. Não de forma consciente ou hipócrita — mas como ajuste automático de código, como falar mais devagar com alguém que aprende a língua. A performance é a realidade social."),
    (48, 2, "IDENTIDADE_FLUIDA", "Nikolai Tesla recusou partilhar o prémio Nobel com Edison — mas também recusou receber qualquer honor individualmente porque dizia que todas as suas ideias vinham 'de fora'. Não sabia bem de onde — intuição, cosmos, ou Deus. A identidade como canal, não como fonte."),
    (48, 3, "IDENTIDADE_FLUIDA", "Os cérebros de monges zen em meditação profunda mostram actividade reduzida no 'default mode network' — a rede que produz pensamento auto-referencial. Quando o 'eu' para de monitorizar-se, o cérebro não fica vazio — fica mais presente. O self pode ser ruído, não sinal."),
    (48, 4, "IDENTIDADE_FLUIDA", "🧵 FIO: Goffman, Tesla, monges zen. O que é que os três revelam sobre o que acontece quando a identidade para de ser o centro?"),

    (49, 1, "IDENTIDADE_FLUIDA", "O prisioneiro de guerra James Stockdale, no Vietname, sobreviveu 7 anos de tortura usando o estoicismo de Epictetus que estudara em Princeton. Disse depois: 'Nunca perdi a minha identidade.' Não a identidade de oficial ou americano — a identidade de alguém que decide como responde ao que acontece."),
    (49, 2, "IDENTIDADE_FLUIDA", "A 'personagem residual' em sociologia: quando uma pessoa perde todos os papéis sociais — emprego, família, saúde — o que resta? Os estudos com idosos e doentes terminais mostram que o que persiste são os valores, não os papéis. A identidade nuclear pode ser ética, não social."),
    (49, 3, "IDENTIDADE_FLUIDA", "En Hokusai, o pintor japonês do século XVIII que criou 'A Grande Onda', assinou as suas obras com nomes diferentes em cada fase da vida: 'o Louco de Pintura', 'o Velho que Aprende', 'o Velho de 90 anos ainda a aprender'. Cada nome era um contrato com uma versão futura de si próprio."),
    (49, 4, "IDENTIDADE_FLUIDA", "🧵 FIO: Stockdale, personagem residual, Hokusai. O que é que os três revelam sobre o núcleo da identidade que sobrevive à perda de tudo o resto?"),

    (50, 1, "IDENTIDADE_FLUIDA", "A 'teoria do espelho' de Cooley: formamos a nossa identidade através do reflexo que imaginamos ver nos olhos dos outros. Não o que os outros realmente pensam — o que imaginamos que pensam. A tua auto-imagem é uma ficção colaborativa baseada em projecções sobre projecções."),
    (50, 2, "IDENTIDADE_FLUIDA", "Jorge Luis Borges escreveu 'O Outro' — um conto onde o Borges idoso encontra o Borges jovem num banco de jardim. Falam. O jovem não acredita no velho. O velho não reconhece o jovem. Somos suficientemente diferentes de quem éramos para sermos estranhos a nós próprios."),
    (50, 3, "IDENTIDADE_FLUIDA", "O 'rites of passage' — rituais de transição — em culturas tradicionais marcavam deliberadamente a morte de uma identidade e o nascimento de outra. A adolescência ocidental perdeu estes rituais e ficou presa num limbo entre infância e adultez sem marco claro de quando a transição aconteceu."),
    (50, 4, "IDENTIDADE_FLUIDA", "🧵 FIO: Cooley, Borges, rites of passage. O que é que os três revelam sobre como a identidade transita sem que percebas?"),

    (51, 1, "IDENTIDADE_FLUIDA", "Friedrich Nietzsche cunhou o conceito de 'Amor Fati' — amor pelo destino, incluindo o sofrimento. Não resignação — entusiasmo activo pelo que és, incluindo as partes que não escolheste. A identidade como afirmação total, não curadoria selectiva."),
    (51, 2, "IDENTIDADE_FLUIDA", "O investigador de xenobiologia Ursula Le Guin imaginou nos seus romances seres sem género fixo. Os estudiosos usaram as suas ficções para desafiar as categorias fixas de identidade de género décadas antes de o mainstream cultural o fazer. A ficção como laboratório de identidade."),
    (51, 3, "IDENTIDADE_FLUIDA", "Os Hopi do Arizona não têm pronomes separados para 'eu' e 'nós' em certos contextos de fala comunitária. A distinção entre self individual e self comunitário dissolve-se linguisticamente. A identidade que sentes como inalienável pode ser um artefacto gramatical."),
    (51, 4, "IDENTIDADE_FLUIDA", "🧵 FIO: Nietzsche Amor Fati, Le Guin, Hopi. O que é que os três revelam sobre os limites da identidade individual como categoria?"),

    (52, 1, "IDENTIDADE_FLUIDA", "O actor Robin Williams disse numa entrevista que sentia medo real antes de cada actuação — não nervosismo, medo. Usava esse medo como sinal de que ia fazer algo que importava. A identidade como performer não elimina a vulnerabilidade — usa-a como combustível."),
    (52, 2, "IDENTIDADE_FLUIDA", "A bióloga Lynn Margulis provou que as mitocôndrias nas nossas células foram originalmente bactérias independentes que 'invadiram' ancestrais das células eucarióticas há 1.5 mil milhões de anos. O teu 'eu' celular já incorporou o outro. A identidade começa por ser simbiose."),
    (52, 3, "IDENTIDADE_FLUIDA", "O efeito 'chameleon' na psicologia social: as pessoas imitam inconscientemente os gestos e posturas uns dos outros durante conversas. Quanto mais empatia sentem, mais imitam. A identidade não é estável — ajusta-se continuamente ao ambiente relacional."),
    (52, 4, "IDENTIDADE_FLUIDA", "🧵 FIO: Williams, mitocôndrias, efeito camaleão. O que é que os três revelam sobre a origem porosa da tua identidade?"),

    (53, 1, "IDENTIDADE_FLUIDA", "Sócrates dizia que a sabedoria começa com 'conhece-te a ti próprio' — mas passava a vida a provar às pessoas que não se conheciam. A ignorância mais perigosa não é sobre o mundo; é sobre si próprio. E é a mais difícil de detectar porque o instrumento de detecção é o mesmo instrumento com o defeito."),
    (53, 2, "IDENTIDADE_FLUIDA", "Os investigadores do 'narrative identity' mostram que as histórias que contas sobre ti mesmo moldam as decisões que tomas. Não as descrevem — as criam. Mudar a história que contas muda quem te tornas. A autobiografia não é registo; é projecto."),
    (53, 3, "IDENTIDADE_FLUIDA", "Chimamanda Ngozi Adichie avisa contra 'o perigo de uma história única' — a tendência de reduzir pessoas, culturas ou continentes a uma narrativa. O mesmo perigo aplica-se ao self: a história única que contas sobre ti é a maior limitação da tua identidade possível."),
    (53, 4, "IDENTIDADE_FLUIDA", "🧵 FIO: Sócrates, narrative identity, Adichie. O que é que os três revelam sobre a história que contas sobre ti que pode estar a limitá-lo?"),

    (54, 1, "IDENTIDADE_FLUIDA", "O 'dunbar number' — o número de relações estáveis que o cérebro humano consegue manter simultaneamente é ~150. Para além deste número, a coesão social colapsa e precisamos de 'identidades de grupo' abstractas. O teu senso de identidade nacional, religiosa, ou de classe é um mecanismo para gerir o que o cérebro não consegue processar individualmente."),
    (54, 2, "IDENTIDADE_FLUIDA", "James Baldwin escreveu: 'Não sei o que vou ser — mas sei o que não serei.' A identidade negativa — definida pelo que se recusa ser — pode ser mais honesta e mais duradoura do que a positiva, que tende a ser aspiracional e portanto sempre adiada."),
    (54, 3, "IDENTIDADE_FLUIDA", "Em genética, a 'epigenética' mostra que os genes que expressas dependem do ambiente. Filhos gémeos idênticos divergem em perfis de expressão genética ao longo da vida. O código é o mesmo; a activação é a história. Identidade como expressão, não como código."),
    (54, 4, "IDENTIDADE_FLUIDA", "🧵 FIO: Dunbar number, Baldwin, epigenética. O que é que os três revelam sobre a fronteira entre identidade individual e contexto?"),

    (55, 1, "IDENTIDADE_FLUIDA", "O filósofo Derek Parfit defendia que a melhor coisa que lhe aconteceu foi perceber que a identidade pessoal não importa. Passou a sentir menos medo, menos possessividade, mais ligação com os outros. Não porque o self desapareceu — porque parou de o proteger como território."),
    (55, 2, "IDENTIDADE_FLUIDA", "A prática budista de 'no-self' (anattā) não diz que não existes — diz que o self que acreditas ser é impermanente e interdependente. Como um remoinho num rio: real, com padrão reconhecível, mas feito de água que está constantemente a passar."),
    (55, 3, "IDENTIDADE_FLUIDA", "Ai Weiwei passou 81 dias detido pelo governo chinês sem acusação formal. Disse depois que a detenção não o mudou — clarificou. As partes da sua identidade que eram performativas desapareceram. O que sobrou era irredutível. A adversidade como destilador de identidade."),
    (55, 4, "IDENTIDADE_FLUIDA", "🧵 FIO: Parfit, anattā, Ai Weiwei. O que é que os três revelam sobre o que da tua identidade é essencial vs performativo?"),

    (56, 1, "IDENTIDADE_FLUIDA", "Os Inuit tradicionais davam aos seus filhos nomes de ancestrais mortos — acreditando que parte do espírito do ancestral habitava a criança. A identidade não começa no nascimento — carrega o peso dos que vieram antes. Tudo o que pensas que és inclui heranças que não escolheste."),
    (56, 2, "IDENTIDADE_FLUIDA", "O neurocientista Antonio Damasio mostrou que o self é gerado pelo cérebro para dar coerência à experiência — é uma construção narrativa, não uma entidade. Mas a construção é necessária: sem self, não há continuidade de acção, não há responsabilidade, não há aprendizagem. A ilusão necessária."),
    (56, 3, "IDENTIDADE_FLUIDA", "Rembrandt pintou mais de 90 auto-retratos ao longo da vida. Não vaidade — investigação. Cada auto-retrato mostra uma versão diferente, às vezes irreconhecível, do mesmo homem. A identidade pintada como laboratório de self ao longo do tempo."),
    (56, 4, "IDENTIDADE_FLUIDA", "🧵 FIO: Inuit nomes ancestrais, Damasio, Rembrandt. O que é que os três revelam sobre a relação entre identidade, herança e tempo?"),

    (57, 1, "IDENTIDADE_FLUIDA", "O escritor Albert Camus escreveu 'O Estrangeiro' a partir de uma experiência pessoal de se sentir alheio à sociedade francesa apesar de ter nascido na Argélia. O protagonista Meursault não sente o que a sociedade espera que sinta. O que parece insensibilidade é recusa de performar emoções não sentidas."),
    (57, 2, "IDENTIDADE_FLUIDA", "Os estudos de 'self-discrepancy theory' de Tory Higgins mostram que a depressão vem do gap entre 'eu actual' e 'eu ideal'; a ansiedade vem do gap entre 'eu actual' e 'eu que deveria ser'. São gaps diferentes com emoções diferentes. Saber qual gap sentes é diagnóstico, não só auto-conhecimento."),
    (57, 3, "IDENTIDADE_FLUIDA", "O conceito africano de Ubuntu — 'sou porque nós somos' — descreve uma identidade radicalmente relacional. Não és primeiro um indivíduo que depois se relaciona — és primeiro uma rede de relações que gera um nó de identidade. A versão ocidental individual do self é filosoficamente minoritária na história humana."),
    (57, 4, "IDENTIDADE_FLUIDA", "🧵 FIO: Camus/Meursault, Higgins, Ubuntu. O que é que os três revelam sobre os diferentes modos de experimentar a identidade?"),

    (58, 1, "IDENTIDADE_FLUIDA", "O conceito de 'passing' — pessoas de cor ou LGBTQ que 'passam' como pertencentes ao grupo dominante — revela que a identidade social é performance que pode ser aprendida e executada. E revela o custo: a vigilância constante de não ser detectado. Identidade como trabalho invisível."),
    (58, 2, "IDENTIDADE_FLUIDA", "Os gémeos siameses Chang e Eng viveram partilhando um fígado. Tinham personalidades radicalmente diferentes — um era tímido, o outro extrovertido; um bebia, o outro era abstémio. A identidade é mais do que o corpo; é mais do que as condições — é uma narrativa que emerge dentro de qualquer constrangimento."),
    (58, 3, "IDENTIDADE_FLUIDA", "O físico Richard Feynman insistia em não ter identidade de 'Nobel laureate'. Recusava comités, honras, cerimónias. Dizia que a pressão de ser 'Feynman o gênio' destrói a capacidade de ser 'Feynman o aprendiz'. A identidade de sucesso como ameaça à capacidade de crescer."),
    (58, 4, "IDENTIDADE_FLUIDA", "🧵 FIO: Passing, gémeos siameses, Feynman. O que é que os três revelam sobre como a identidade externa pode contradizer ou limitar a identidade interna?"),

    (59, 1, "IDENTIDADE_FLUIDA", "Paul de Tarsus escreveu 'já não sou eu que vivo, é Cristo que vive em mim' — a descrição mais radical de substituição de identidade da literatura ocidental. Independentemente da crença, a estrutura é interessante: é possível reorganizar tão fundamentalmente o centro de identidade que o 'eu' anterior deixa de ser o sujeito."),
    (59, 2, "IDENTIDADE_FLUIDA", "O antropólogo Clifford Geertz argumentou que a identidade é 'cultura densa' — não pode ser traduzida fora do contexto onde faz sentido. Um gesto rápido de pálpebra pode ser um tique, um piscar de cumplicidade, ou imitação de um piscar. O mesmo comportamento tem identidades radicalmente diferentes."),
    (59, 3, "IDENTIDADE_FLUIDA", "O dançarino de butō japonês Kazuo Ohno estreou a sua obra mais celebrada com 67 anos — interpretando 'La Argentina', uma bailarina morta que admirara em 1929. A identidade que performou durante 70 anos como artista emergiu de uma imagem que viu em 1929 e nunca esqueceu. A semente da identidade pode ter décadas de latência."),
    (59, 4, "IDENTIDADE_FLUIDA", "🧵 FIO: Paulo de Tarsus, Geertz, Kazuo Ohno. O que é que os três revelam sobre a possibilidade de reorganização radical da identidade?"),

    (60, 1, "IDENTIDADE_FLUIDA", "O 'spotlight effect' — a tendência para acharmos que os outros nos prestam mais atenção do que realmente prestam. Os estudos mostram consistentemente que os outros notam muito menos as nossas 'falhas' ou 'momentos constrangedores' do que esperamos. Grande parte da gestão de identidade é para uma audiência que não existe."),
    (60, 2, "IDENTIDADE_FLUIDA", "Primo Levi, sobrevivente de Auschwitz e químico de profissão, escreveu que a identidade mais estável que manteve no campo foi a de 'homem que observa e toma notas'. Não italiano, não judeu, não prisioneiro — observador. A identidade como postura de relação com a realidade, não como categoria."),
    (60, 3, "IDENTIDADE_FLUIDA", "A 'plasticidade neuronal' adulta — a descoberta de que o cérebro adulto continua a criar novas conexões em resposta a experiências — é a prova biológica de que a identidade não está fixada. Cada experiência nova literalmente reconstrói o substrato físico do self."),
    (60, 4, "IDENTIDADE_FLUIDA", "🧵 FIO: Spotlight effect, Primo Levi, plasticidade neuronal. O que é que os três revelam sobre quão fixada é realmente a tua identidade?"),

    # =========================================================================
    # CATEGORIA 4: PODER_INVISIVEL — como o poder realmente funciona (61-80)
    # =========================================================================

    (61, 1, "PODER_INVISIVEL", "Michel Foucault passou a vida a estudar como o poder opera através de sistemas, não de indivíduos. Hospitais, prisões, escolas — não são apenas edifícios; são tecnologias de normalização que produzem certos tipos de pessoas. O poder mais eficaz é o que não precisa de ameaças porque já moldou o que consideras normal."),
    (61, 2, "PODER_INVISIVEL", "Os romanos inventaram o 'bread and circuses' — panem et circenses. Não como cinismo — como política deliberada. Enquanto o povo tem pão barato e espectáculo gratuito, não questiona quem tem o poder de o alimentar e entreter. O controlo através da satisfação é mais eficiente do que o controlo através do medo."),
    (61, 3, "PODER_INVISIVEL", "Pierre Bourdieu cunhou 'capital simbólico' — o prestígio, honra e reconhecimento que funcionam como recursos económicos. Podes não ter dinheiro mas ter reputação que te abre portas. Podes ter dinheiro mas não ter o acento certo que te deixa entrar em certos círculos. O poder real é a capacidade de converter um tipo de capital no outro."),
    (61, 4, "PODER_INVISIVEL", "🧵 FIO: Foucault, panem et circenses, Bourdieu. O que é que os três revelam sobre as formas de poder que actuam sobre ti sem que precises de as obedecer?"),

    (62, 1, "PODER_INVISIVEL", "O 'Efeito Mateus' na ciência: os cientistas famosos recebem mais crédito por trabalho colaborativo, mais financiamento, mais oportunidades — independentemente da qualidade relativa. 'Para quem tem, dar-se-á mais.' O poder inicial compõe-se como capital financeiro. A vantagem inicial torna-se estrutural."),
    (62, 2, "PODER_INVISIVEL", "Sun Tzu ensinava que a vitória suprema é vencer sem combater — através de posicionamento estratégico que torna a batalha desnecessária. A maioria das pessoas investe em capacidades de combate. Os que têm poder real investem em criar condições onde não precisam de combater."),
    (62, 3, "PODER_INVISIVEL", "O linguista George Lakoff mostrou que quem controla a metáfora controla o debate. 'Guerra ao crime', 'flexi-segurança', 'austeridade' — cada frame predetermina o que é possível pensar sobre o assunto. Controlar o vocabulário é controlar o espaço de possibilidades."),
    (62, 4, "PODER_INVISIVEL", "🧵 FIO: Efeito Mateus, Sun Tzu, Lakoff. O que é que os três revelam sobre como o poder se acumula sem precisar de confronto direto?"),
    # CATEGORIA 5: TEMPO_PERCEBIDO — como o tempo realmente funciona (89-108)
    # =========================================================================

    (89, 1, "TEMPO_PERCEBIDO", "O físico Carlo Rovelli defende que o tempo não existe como dimensão fundamental do universo — é uma propriedade emergente de sistemas com muitas partículas. A seta do tempo é entropia, não física básica. O passado e o futuro são construções do cérebro, não factos do cosmos."),
    (89, 2, "TEMPO_PERCEBIDO", "Os Aymara da Bolívia e Peru concebem o futuro como estando atrás de si — porque não o podem ver — e o passado à frente, porque o viram e conhecem. A metáfora espacial do tempo é culturalmente variável. O 'futuro à frente' que sentes como óbvio é uma escolha linguística, não uma verdade."),
    (89, 3, "TEMPO_PERCEBIDO", "William James observou que o tempo parece mais curto à medida que envelhecemos porque cada ano representa uma fracção menor do total vivido. Um ano tem 100% da experiência para uma criança de 1 ano; apenas 2% para alguém de 50. A solução: acumular experiências novas que criem mais 'anchors' na memória."),
    (89, 4, "TEMPO_PERCEBIDO", "🧵 FIO: Rovelli, Aymara, William James. O que é que os três revelam sobre a relação entre a tua experiência do tempo e a tua vida?"),

    (90, 1, "TEMPO_PERCEBIDO", "O conceito japonês de 'ma' — a pausa, o espaço entre notas, o silêncio entre palavras. Na arquitectura, na música, na conversa japonesa, ma é tão importante quanto o conteúdo. A qualidade do que dizes é inseparável da qualidade dos silêncios que o rodeiam."),
    (90, 2, "TEMPO_PERCEBIDO", "Os neurocientistas descobriram que o cérebro opera em 'frames' discretos de 100 milissegundos — não em fluxo contínuo. A sensação de continuidade da consciência é uma ilusão de pós-processamento. Não experiencias o presente; experiencias uma reconstrução narrativa do que acaba de acontecer."),
    (90, 3, "TEMPO_PERCEBIDO", "Proust dedicou 3000 páginas a explorar como um sabor pode reactivar décadas de memória. O que descobriu não foi sobre o passado — foi sobre como o presente contém todo o passado em estado latente. A memória não é arquivo; é potencial activo."),
    (90, 4, "TEMPO_PERCEBIDO", "🧵 FIO: Ma japonês, frames cerebrais, Proust. O que é que os três revelam sobre a qualidade da tua relação com o presente?"),

    (91, 1, "TEMPO_PERCEBIDO", "O 'flow' de Csikszentmihalyi — o estado em que o tempo desaparece e a performance é máxima — requer que a dificuldade da tarefa esteja no limite superior das tuas capacidades. Demasiado fácil: tédio. Demasiado difícil: ansiedade. O tempo rico vive na aresta do que consegues mas apenas com esforço."),
    (91, 2, "TEMPO_PERCEBIDO", "Os monges trappistas vivem em silêncio quase total e organizam o dia em torno das horas canónicas — sete momentos de oração que dividem o tempo em blocos sagrados. Não é superstição: é arquitectura temporal que impede que os dias sejam indistintos. Sem marcos, o tempo dissolve-se."),
    (91, 3, "TEMPO_PERCEBIDO", "Seneca escreveu 'Sobre a Brevidade da Vida' e começa com uma provocação: a vida não é curta — é que a desperdiçamos. A maioria das pessoas passa o tempo como se fosse infinito e só percebe a escassez tarde. O tempo é o único recurso não renovável que não contabilizas."),
    (91, 4, "TEMPO_PERCEBIDO", "🧵 FIO: Csikszentmihalyi, monges trappistas, Seneca. O que é que os três revelam sobre como arquitectar o tempo em vez de apenas vivê-lo?"),

    (92, 1, "TEMPO_PERCEBIDO", "O fenómeno da 'reminiscência' em psicologia: adultos idosos recordam com desproporcionada clareza os eventos entre os 15 e 25 anos. Esse período — chamado 'reminiscence bump' — é quando mais coisas aconteceram pela primeira vez. A novidade cria densidade memorial. Uma vida de rotina parece breve no fim."),
    (92, 2, "TEMPO_PERCEBIDO", "O Deep Time — o conceito geológico de tempo em escalas de milhões de anos — foi a descoberta mais perturbadora do século XIX, mais do que Darwin. Se a Terra tem 4.5 mil milhões de anos e os humanos existem há 200.000, toda a história registada é os últimos 0.003% do tempo terrestre. A urgência humana é perspectiva, não facto."),
    (92, 3, "TEMPO_PERCEBIDO", "Os Pirahã da Amazónia não têm linguagem de passado ou futuro — apenas presente imediato e presente distante. Não acumulam histórias de gerações anteriores. Vivem num eterno presente. Os investigadores relatam que têm ansiedade radicalmente menor do que populações ocidentais. A linguagem temporal pode ser uma fonte de sofrimento."),
    (92, 4, "TEMPO_PERCEBIDO", "🧵 FIO: Reminiscence bump, Deep Time, Pirahã. O que é que os três revelam sobre como a escala temporal em que vives molda quem és?"),

    (93, 1, "TEMPO_PERCEBIDO", "O 'ultradian rhythm' — o ciclo biológico de 90 minutos que o cérebro humano segue durante o dia, alternando entre estados de alta e baixa performance. Os estudos de Anders Ericsson sobre prática deliberada mostram que os melhores do mundo trabalham em blocos de 90 minutos com pausas completas. Não é força de vontade; é biologia."),
    (93, 2, "TEMPO_PERCEBIDO", "Henry David Thoreau foi para Walden Pond 'viver deliberadamente' — para confrontar apenas os factos essenciais da vida. O experimento durou 2 anos, 2 meses, 2 dias. O que descobriu não foi sobre a natureza; foi sobre quanto tempo passamos a viver a vida de outros em vez da nossa."),
    (93, 3, "TEMPO_PERCEBIDO", "O arquitecto Tadao Ando projecta edifícios em torno da luz — não das paredes. O que interessa não é a estrutura mas como a luz atravessa os espaços ao longo do dia. O tempo torna-se material de construção. Um edifício de Ando é diferente a cada hora do dia."),
    (93, 4, "TEMPO_PERCEBIDO", "🧵 FIO: Ultradian rhythm, Thoreau, Tadao Ando. O que é que os três revelam sobre a diferença entre gerir o tempo e habitar o tempo?"),

    (94, 1, "TEMPO_PERCEBIDO", "O 'tempus fugit' romano — o tempo foge — era originalmente uma observação de Virgílio sobre como a primavera passa enquanto falamos sobre agricultura. O contexto era agrícola: o ponto era que a acção tem janelas que fecham. A urgência não é existencial — é sazonal. Há tempo para tudo mas não ao mesmo tempo."),
    (94, 2, "TEMPO_PERCEBIDO", "Os jogadores de xadrez de elite vêem o tabuleiro de forma fundamentalmente diferente dos iniciantes. Onde o iniciante vê peças, o mestre vê padrões; onde o iniciante vê o presente, o mestre vê cinco jogadas à frente simultaneamente. A competência transforma o tempo percebido: o futuro fica mais habitável."),
    (94, 3, "TEMPO_PERCEBIDO", "Annie Dillard: 'Como passamos os nossos dias é como passamos as nossas vidas.' Não há diferença entre a gestão micro e a gestão macro do tempo. O dia de hoje é literalmente o que a tua vida é. Não é metáfora — é aritmética."),
    (94, 4, "TEMPO_PERCEBIDO", "🧵 FIO: Tempus fugit, xadrez, Annie Dillard. O que é que os três revelam sobre a relação entre a qualidade dos teus dias e a qualidade da tua vida?"),

    (95, 1, "TEMPO_PERCEBIDO", "O 'chronos' grego — tempo linear, sequencial, mensurável — e o 'kairos' — o momento oportuno, o tempo certo para a acção certa. Os antigos distinguiam dois tipos de tempo que o português comprime numa única palavra. Muito do sofrimento moderno é chronos sem kairos — muitas horas, poucos momentos que importam."),
    (95, 2, "TEMPO_PERCEBIDO", "Os estudos de deathbed regrets — o que as pessoas lamentam no fim da vida — têm uma consistência perturbadora: raramente lamentam não ter trabalhado mais; quase sempre lamentam não ter tido coragem de viver a vida que queriam, não de outros. O arrependimento tem uma gramática previsível."),
    (95, 3, "TEMPO_PERCEBIDO", "O físico Julian Barbour escreveu 'The End of Time' argumentando que o universo é uma colecção de 'nows' — momentos presentes sem ordem necessária. A sequência temporal que experienciamos pode ser uma construção do cérebro, não uma propriedade do cosmos. O passado e o futuro existem apenas como memória e antecipação."),
    (95, 4, "TEMPO_PERCEBIDO", "🧵 FIO: Chronos vs kairos, deathbed regrets, Barbour. O que é que os três revelam sobre como investes o tempo que é realmente teu?"),

    (96, 1, "TEMPO_PERCEBIDO", "O 'paradoxo da escolha' de Barry Schwartz: mais opções produzem mais arrependimento, não mais satisfação. Quando tens poucas opções e escolhes, reconcilias-te com a escolha. Quando tens muitas, continues a comparar com as que não escolheste. A abundância de possibilidades pode paralisar o presente."),
    (96, 2, "TEMPO_PERCEBIDO", "Os Aborígenes australianos têm uma relação com o tempo radicalmente não-linear — o 'Sonho' ou 'Dreamtime' é simultaneamente passado ancestral, presente e futuro potencial, coexistindo. Não é misticismo vago; é uma ontologia onde o tempo é espacial em vez de sequencial. Diferentes gramáticas temporais produzem diferentes formas de ser."),
    (96, 3, "TEMPO_PERCEBIDO", "Mihail Eminescu, o poeta romeno, escreveu sobre o 'timp înghețat' — tempo congelado — nos momentos de amor ou de contemplação intensa. A ciência confirma: em estados de alta emoção ou perigo, o cérebro aumenta a taxa de processamento e o tempo subjectivo dilata. Os momentos que 'duram para sempre' são neurologicamente densos."),
    (96, 4, "TEMPO_PERCEBIDO", "🧵 FIO: Paradoxo da escolha, Dreamtime, tempo congelado. O que é que os três revelam sobre quando o tempo se expande e quando colapsa?"),

    (97, 1, "TEMPO_PERCEBIDO", "O relógio mecânico foi inventado pelos mosteiros medievais para coordenar as horas de oração. Antes do relógio, o tempo era local, solar, subjectivo. O relógio universalizou o tempo e tornou-o mensurável e vendável. O conceito de 'perder tempo' só existe desde a Revolução Industrial — antes não havia tempo a perder."),
    (97, 2, "TEMPO_PERCEBIDO", "Nikola Tesla dormia apenas 2 horas por noite durante períodos de trabalho intenso — e creditava a sua produtividade a isso. Investigação moderna mostra que 2% da população é 'short sleeper' geneticamente — para os restantes 98%, a privação de sono é degradação cognitiva silenciosa. Saber que tipo de organismo és é mais útil do que imitar génios."),
    (97, 3, "TEMPO_PERCEBIDO", "Marcus Aurelius praticava 'memento mori' — lembrar a morte — não como depressão, mas como clarificador de prioridades. Quando imaginas que hoje pode ser o último dia, a maioria das fontes de ansiedade dissolve-se. O que fica é o que realmente importa."),
    (97, 4, "TEMPO_PERCEBIDO", "🧵 FIO: Relógio mecânico, Tesla/sono, memento mori. O que é que os três revelam sobre quem define como usas o teu tempo?"),

    (98, 1, "TEMPO_PERCEBIDO", "A 'urgency bias' — o cérebro prioriza tarefas urgentes sobre importantes mesmo quando sabe que as importantes têm mais impacto. Um email que pede resposta imediata bate uma sessão de trabalho profundo que mudaria a tua trajectória. O imediato sequestra o significativo por design neurológico."),
    (98, 2, "TEMPO_PERCEBIDO", "O historiador Fernand Braudel dividiu o tempo histórico em três camadas: eventos (dias, anos), conjunturas (décadas), e estruturas de longa duração (séculos, milénios). Os eventos que os jornais cobrem são a camada mais superficial e menos determinante. O que molda vidas são as estruturas que ninguém cobre porque não cabem num título."),
    (98, 3, "TEMPO_PERCEBIDO", "Os budistas tibetanos praticam visualizações de morte detalhadas — não como preparação para morrer mas como prática de não adiar. Cada visualização produz o mesmo insight: a maioria das preocupações actuais desaparece quando colocadas no contexto do fim. O futuro como ferramenta de limpeza do presente."),
    (98, 4, "TEMPO_PERCEBIDO", "🧵 FIO: Urgency bias, Braudel, visualização budista. O que é que os três revelam sobre a diferença entre o tempo que consome e o tempo que constrói?"),

    (99, 1, "TEMPO_PERCEBIDO", "Isaac Newton e Leibniz inventaram o cálculo independentemente no mesmo período histórico. Darwin e Wallace chegaram à evolução por selecção natural ao mesmo tempo. O 'multiple discovery' é comum na ciência — sugere que as ideias emergem quando o tempo está maduro, não quando o indivíduo está pronto. Às vezes estás atrasado ou adiantado em relação ao tempo disponível para a tua ideia."),
    (99, 2, "TEMPO_PERCEBIDO", "A cerimónia do chá japonesa — chadō — é uma prática de tornar o tempo denso através do ritual. Cada gesto é deliberado, cada utensílio tem história, cada encontro é único e irrepetível. 'Ichi-go ichi-e': este momento não voltará. O antídoto para a dilução do tempo é a atenção intencional ao irreversível."),
    (99, 3, "TEMPO_PERCEBIDO", "Elizabeth Bishop perdeu a mãe com 5 anos e passou o resto da vida a escrever sobre perda — mas com uma precisão e contenção que transformava o luto em forma. Disse: 'A arte de perder não é difícil de dominar.' O tempo não cura as perdas; as perdas ensinam como habitar o tempo que resta."),
    (99, 4, "TEMPO_PERCEBIDO", "🧵 FIO: Multiple discovery, chadō, Elizabeth Bishop. O que é que os três revelam sobre a relação entre tempo, singularidade e perda?"),

    (100, 1, "TEMPO_PERCEBIDO", "O 'peak-end rule' de Kahneman: avaliamos experiências não pela média mas pelo pico emocional e pelo final. Uma consulta médica dolorosa que termina suavemente é recordada como menos má do que uma menos dolorosa que termina abruptamente. Não gerimos experiências; gerimos memórias de experiências."),
    (100, 2, "TEMPO_PERCEBIDO", "Os Vikings não tinham noção de velhice como declínio — o guerreiro mais velho era o mais respeitado porque tinha sobrevivido mais. O envelhecimento não era a perda de capacidade; era a acumulação de prova. A narrativa cultural do tempo molda o que o tempo significa para o teu corpo."),
    (100, 3, "TEMPO_PERCEBIDO", "O compositor John Cage escreveu '4'33''— quatro minutos e trinta e três segundos de silêncio executado por músicos em palco. O público ouvia os seus próprios sons — respiração, tosse, cadeiras, trânsito lá fora. A peça demonstrava que o silêncio não existe; só existe atenção mal colocada."),
    (100, 4, "TEMPO_PERCEBIDO", "🧵 FIO: Peak-end rule, Vikings, John Cage. O que é que os três revelam sobre como a forma como terminas as coisas molda o que recordas delas?"),

    (101, 1, "TEMPO_PERCEBIDO", "A 'segunda lei da termodinâmica' implica que o universo tende para a desordem crescente. Os seres vivos são ilhas locais de ordem que se mantêm à custa de aumentar a desordem à sua volta. Crescer, criar ordem, aprender — são actos de resistência termodinâmica que têm um custo energético real."),
    (101, 2, "TEMPO_PERCEBIDO", "O economista Paul Samuelson disse: 'O mercado de acções previu nove das últimas cinco recessões.' A maioria das preocupações sobre o futuro nunca se materializa. O estudo mostra que 85-90% do que as pessoas temem que vá acontecer, não acontece. O futuro que habitas na tua cabeça é uma ficção pessimista."),
    (101, 3, "TEMPO_PERCEBIDO", "Os índios Lakota terminam cada oração com 'Mitákuye Oyásʼiŋ' — 'todas as minhas relações' ou 'somos todos um'. Não como sentimento — como reconhecimento ontológico de que cada acto individual existe dentro de uma rede de relações que inclui os mortos, os vivos e os ainda não nascidos. O tempo é uma continuidade relacional."),
    (101, 4, "TEMPO_PERCEBIDO", "🧵 FIO: Termodinâmica, Samuelson, Lakota. O que é que os três revelam sobre o tempo como recurso, ilusão e responsabilidade?"),

    (102, 1, "TEMPO_PERCEBIDO", "Os estudos sobre 'ego depletion' mostram que a força de vontade diminui ao longo do dia — cada decisão consome um recurso finito. Os juízes israelitas concediam liberdade condicional em 65% dos casos de manhã e em menos de 10% ao final do dia, independentemente dos crimes. A hora em que decides determina o que decides."),
    (102, 2, "TEMPO_PERCEBIDO", "Virginia Woolf escrevia de manhã cedo, antes de qualquer interacção social. Dizia que precisava de apanhar o seu cérebro antes de ele pertencer ao dia. O tempo mais valioso pode ser o que acontece antes de o mundo reivindicar a tua atenção."),
    (102, 3, "TEMPO_PERCEBIDO", "O relógio circadiano existe em cada célula do corpo — não apenas no cérebro. Fígado, pulmões, músculo cardíaco têm os seus próprios ciclos de 24 horas sincronizados com a luz. Trabalhar contra o ritmo circadiano não é apenas inconfortável — é literalmente desfasar os relógios do teu organismo."),
    (102, 4, "TEMPO_PERCEBIDO", "🧵 FIO: Ego depletion, Virginia Woolf, relógio circadiano. O que é que os três revelam sobre as horas do dia em que realmente és quem queres ser?"),

    (103, 1, "TEMPO_PERCEBIDO", "O 'tempo de Deus' nas culturas da África Subsahariana — 'African time' — não é atraso; é uma hierarquia de prioridades em que relações têm precedência sobre horários. Quando alguém chega 'tarde' é porque encontrou alguém que precisava de atenção no caminho. O conflito entre culturas de tempo é um conflito de valores, não de pontualidade."),
    (103, 2, "TEMPO_PERCEBIDO", "O neurocientista David Eagleman descobriu que nos momentos de perigo real — quedas, acidentes — o tempo não abranda literalmente. O cérebro grava mais detalhes por segundo. A densidade de memória cria a ilusão de lentidão em retrospectiva. O que parece 'mais tempo' é mais atenção."),
    (103, 3, "TEMPO_PERCEBIDO", "Bertrand Russell aos 97 anos disse que o maior erro da sua vida foi não ter comido menos açúcar. O segundo era ter passado demasiado tempo preocupado com problemas que se resolveram sozinhos. A retrospectiva dos mais velhos é consistente: a maioria das urgências eram ilusões."),
    (103, 4, "TEMPO_PERCEBIDO", "🧵 FIO: African time, Eagleman, Russell aos 97. O que é que os três revelam sobre o tempo como escolha cultural e pessoal?"),

    (104, 1, "TEMPO_PERCEBIDO", "A 'teoria das janelas partidas' em criminologia: ambientes com sinais visíveis de abandono — janelas partidas, graffiti — induzem comportamento anti-social nos seus habitantes. O ambiente temporal funciona igual: um espaço sem estrutura temporal induz procrastinação. O ambiente arquitecta o comportamento."),
    (104, 2, "TEMPO_PERCEBIDO", "Simone Weil escreveu: 'A atenção é a forma mais rara e pura de generosidade.' Dar atenção total a alguém — sem o telefone, sem o próximo pensamento — é dar-lhe tempo de qualidade, não de quantidade. A atenção é o tempo na sua forma mais valiosa."),
    (104, 3, "TEMPO_PERCEBIDO", "Em astronomia, quando olhas para uma estrela a 1000 anos-luz de distância, vês-a como era há 1000 anos. Alguns dos pontos de luz que vemos já não existem — são fantasmas de estrelas extintas. O presente que observas é sempre o passado de outro lugar. O presente absoluto não existe a escalas cósmicas."),
    (104, 4, "TEMPO_PERCEBIDO", "🧵 FIO: Janelas partidas, Simone Weil, estrelas extintas. O que é que os três revelam sobre o que é realmente o presente em que vives?"),

    (105, 1, "TEMPO_PERCEBIDO", "O 'sunk cost fallacy' — continuar um caminho ruim porque já investiste muito para parar. Funciona com dinheiro, relacionamentos, carreiras, crenças. O passado não pode ser recuperado; o futuro pode ser moldado. Toda a decisão inteligente ignora o passado e olha apenas para a frente. É biologicamente difícil; é matematicamente óbvio."),
    (105, 2, "TEMPO_PERCEBIDO", "Os Celtas celebravam o Samhain — o início do ano — em Novembro, quando as colheitas estavam recolhidas e a escuridão crescia. O novo ano começa na morte, não no renascer. É uma gramática temporal de preparação na escuridão em vez de celebração na luz. A tua relação com os fins determina a tua relação com os começos."),
    (105, 3, "TEMPO_PERCEBIDO", "Oliver Sacks — neurologista e escritor — foi diagnosticado com cancro terminal e escreveu ensaios sobre a gratidão de ter vivido o tempo que teve. Não ficção sobre a morte — actos de atenção intensa ao que restava. A finitude como instrumento óptico que clarifica o que importa."),
    (105, 4, "TEMPO_PERCEBIDO", "🧵 FIO: Sunk cost, Samhain, Oliver Sacks. O que é que os três revelam sobre como a relação com o fim molda o uso do tempo presente?"),

    (106, 1, "TEMPO_PERCEBIDO", "O 'deep work' de Cal Newport: a capacidade de trabalho cognitivo sem distracção está a tornar-se rara ao mesmo tempo que se torna mais valiosa. Cada notificação custa em média 23 minutos de recuperação de foco. Não perdes segundos — perdes horas. A atenção fragmentada é o roubo de tempo mais aceite culturalmente."),
    (106, 2, "TEMPO_PERCEBIDO", "O conceito islâmico de 'Inshallah' — se Deus quiser — é frequentemente mal interpretado como fatalismo. O uso original era um reconhecimento activo de que o futuro está fora do controlo humano; o presente é o único espaço de acção real. Não resignação — localização precisa de onde a agência existe."),
    (106, 3, "TEMPO_PERCEBIDO", "As células do hipocampo 'place cells' e 'time cells' codificam memória como localização no espaço e no tempo simultaneamente. Para o cérebro, quando e onde são a mesma coisa. A memória não é um arquivo — é um mapa. Viver em lugares diferentes cria memórias temporalmente mais ricas."),
    (106, 4, "TEMPO_PERCEBIDO", "🧵 FIO: Deep work, Inshallah, place cells. O que é que os três revelam sobre onde a tua atenção realmente está enquanto o teu tempo passa?"),

    (107, 1, "TEMPO_PERCEBIDO", "O filósofo Henri Bergson distinguia 'durée' — a experiência subjectiva contínua do tempo — do tempo mensurável do relógio. A ciência pode medir o segundo; não pode medir o que é viver um segundo de terror vs um segundo de êxtase. São a mesma duração e experiências completamente distintas."),
    (107, 2, "TEMPO_PERCEBIDO", "Os escribas medievais que copiavam manuscritos à mão cometiam consistentemente mais erros no final do dia — não por fadiga muscular, mas por 'vigilance decrement': a atenção humana não consegue manter o mesmo nível por períodos prolongados sem oscilações previsíveis. O tempo de qualidade é biologicamente limitado."),
    (107, 3, "TEMPO_PERCEBIDO", "O poeta Rainer Maria Rilke passou anos sem conseguir escrever. Disse que esperava que as suas experiências 'ficassem maduras' — que o tempo entre o evento e a escrita era parte do processo criativo, não um obstáculo. Algumas coisas só existem completamente depois de terem envelhecido na memória."),
    (107, 4, "TEMPO_PERCEBIDO", "🧵 FIO: Bergson, escribas medievais, Rilke. O que é que os três revelam sobre a diferença entre tempo vivido e tempo medido?"),

    (108, 1, "TEMPO_PERCEBIDO", "A 'tirania da urgência' — as coisas urgentes quase nunca são as importantes; as importantes quase nunca são urgentes. Dwight Eisenhower organizava as decisões numa matriz 2×2: urgente/importante, urgente/não importante, não urgente/importante, não urgente/não importante. A maioria das pessoas vive no primeiro quadrante e ignora o terceiro, que é onde a vida muda."),
    (108, 2, "TEMPO_PERCEBIDO", "O poeta T.S. Eliot escreveu: 'Tivemos a experiência mas perdemos o significado.' A distância reflexiva — o tempo entre o evento e a sua interpretação — é o que converte experiência em sabedoria. Viver muito depressa não aumenta a experiência; aumenta a quantidade e diminui a qualidade."),
    (108, 3, "TEMPO_PERCEBIDO", "Os Hopi têm um conceito, 'Koyaanisqatsi', que significa 'vida fora de equilíbrio' ou 'vida em colapso que requer outra forma de viver'. O documentário homónimo de 1982 mostrou imagens de cidades modernas em time-lapse. Aos Hopi, a velocidade moderna era literalmente uma condição patológica do tempo."),
    (108, 4, "TEMPO_PERCEBIDO", "🧵 FIO: Matriz Eisenhower, T.S. Eliot, Koyaanisqatsi. O que é que os três revelam sobre a velocidade a que realmente deves viver para crescer?"),

    # =========================================================================
    # CATEGORIA 6: CRIATIVIDADE_REAL — de onde vêm as ideias (109-128)
    # =========================================================================

    (109, 1, "CRIATIVIDADE_REAL", "Os estudos de criatividade de Teresa Amabile mostram que a criatividade colapsa sob pressão de avaliação externa. As crianças que pintavam para receber recompensas perdiam o interesse mais rapidamente que as que pintavam sem recompensa. A criatividade é intrinsecamente motivada ou não é."),
    (109, 2, "CRIATIVIDADE_REAL", "Kekulé descobriu a estrutura do benzeno num sonho em que uma serpente mordia a própria cauda — o símbolo do ouroboros. A solução para o problema que ocupara a sua mente consciente chegou durante o sono. O inconsciente trabalha ininterruptamente em problemas que o consciente abandonou."),
    (109, 3, "CRIATIVIDADE_REAL", "O 'combinatório' de Arthur Koestler: toda a ideia criativa é uma 'bisociação' — a colisão inesperada de dois frames de referência que habitualmente não se encontram. Quanto mais distintos os teus domínios de interesse, mais improvável e poderosa a colisão. A especialização estreita é o inimigo da originalidade."),
    (109, 4, "CRIATIVIDADE_REAL", "🧵 FIO: Amabile, Kekulé, Koestler. O que é que os três revelam sobre as condições que tornam possível a criatividade genuína?"),

    (110, 1, "CRIATIVIDADE_REAL", "Miles Davis dizia que a música que não tocas é tão importante quanto a que tocas. O espaço entre as notas — o silêncio deliberado — cria tensão, respiração, significado. A criatividade não é preencher espaços; é saber que espaços deixar."),
    (110, 2, "CRIATIVIDADE_REAL", "Os estudos de 'incubation' na criatividade cognitiva: deixar um problema de lado activamente melhora a qualidade das soluções. O cérebro continua a trabalhar em modo 'background' durante actividades não relacionadas. O descanso não é o oposto do trabalho criativo — é parte do processo."),
    (110, 3, "CRIATIVIDADE_REAL", "Picasso disse: 'Os bons artistas copiam; os grandes artistas roubam.' Não era sobre plágio — era sobre digestão total. Copiar é imitar a superfície; roubar é absorver o princípio e reemitir transformado. A originalidade é a terceira geração da influência."),
    (110, 4, "CRIATIVIDADE_REAL", "🧵 FIO: Miles Davis, incubation, Picasso. O que é que os três revelam sobre como as ideias realmente chegam?"),

    (111, 1, "CRIATIVIDADE_REAL", "O conceito de 'serendipity' foi cunhado por Horace Walpole em 1754 baseado no conto persa 'Os Três Príncipes de Serendip' — que descobriam coisas que não procuravam através de perspicácia e acidente. Serendipidade não é sorte aleatória; é a capacidade de reconhecer o valor do inesperado. Requer estar suficientemente aberto para ver o que não procuravas."),
    (111, 2, "CRIATIVIDADE_REAL", "O compositor Erik Satie criou a 'música de mobília' — música deliberadamente projectada para não ser ouvida, para servir de fundo como o papel de parede. Quando estreou, o público insistiu em parar de conversar e ouvi-la. Satie ficou furioso. A obra mais radical pode ser a que recusa a atenção que o contexto exige."),
    (111, 3, "CRIATIVIDADE_REAL", "Os neurocientistas descobriram que o cérebro em estado de devaneio — 'mind wandering' — activa a mesma rede neural que a criatividade e a empatia. O cérebro que nunca descansa nunca divaga; o que nunca divaga nunca tem as suas melhores ideias. O tédio é o fertilizante da originalidade."),
    (111, 4, "CRIATIVIDADE_REAL", "🧵 FIO: Serendipidade, Satie, mind wandering. O que é que os três revelam sobre o papel da não-intencionalidade na criatividade?"),

    (112, 1, "CRIATIVIDADE_REAL", "O 'constraintismo criativo': os estudos mostram consistentemente que restrições artificiais aumentam a criatividade em vez de a diminuir. O soneto tem 14 versos e rima forçada — e produziu Shakespeare. Twitter tem 280 caracteres — e mudou o discurso político. A liberdade total paralisa; a restrição liberta."),
    (112, 2, "CRIATIVIDADE_REAL", "Henri Matisse perdeu a capacidade de pintar em pé depois de uma operação aos 70 anos. Começou a fazer colagens com tesoura e papel colorido. As suas obras mais celebradas e mais influentes vêm dessa fase. A perda de um modo de trabalhar forçou a descoberta do melhor modo."),
    (112, 3, "CRIATIVIDADE_REAL", "Os índios Navajo criavam tapetes com um 'fio de espírito' deliberadamente imperfeito — uma falha intencional que permitia ao espírito sair da obra. A perfeição era considerada arrogância; a imperfeição deliberada era sabedoria. Obras que fingem ser perfeitas prendem quem as criou."),
    (112, 4, "CRIATIVIDADE_REAL", "🧵 FIO: Constraintismo, Matisse, fio de espírito Navajo. O que é que os três revelam sobre o papel da limitação e da imperfeição na criação?"),

    (113, 1, "CRIATIVIDADE_REAL", "Glenn Gould gravou as Variações Goldberg de Bach duas vezes — em 1955 com 22 anos, e em 1981 um ano antes de morrer. São a mesma partitura e são obras completamente diferentes. A primeira é exuberante, rápida, brilhante. A segunda é lenta, interior, definitiva. O mesmo criador com décadas de vida entre si cria obra nova a partir do mesmo material."),
    (113, 2, "CRIATIVIDADE_REAL", "A 'teoria das inteligências múltiplas' de Howard Gardner identificou 8 tipos de inteligência não capturados pelo QI — musical, corporal-cinestésica, naturalista, interpessoal, intrapessoal. A maioria das escolas treina 2 e ignora 6. Podes ser radicalmente criativo num domínio que nunca explorei porque ninguém te disse que eras bom nisso."),
    (113, 3, "CRIATIVIDADE_REAL", "Toni Morrison disse que escrevia os livros que queria ler e que não existiam. Não escrevia para o mercado, para a crítica, para os prémios — escrevia para a versão de si que precisava daquelas histórias. A obra mais honesta é a que preenche uma lacuna no mundo que só tu consegues ver."),
    (113, 4, "CRIATIVIDADE_REAL", "🧵 FIO: Gould, Gardner, Toni Morrison. O que é que os três revelam sobre a origem das obras que só tu podes criar?"),

    (114, 1, "CRIATIVIDADE_REAL", "O 'flow' criativo e o 'ego dissolution' partilham a mesma neurologia: redução de actividade no córtex pré-frontal — a área responsável pela auto-monitorização crítica. A censura interna é o principal inimigo da criatividade. Para criar livremente, parte do cérebro que julga tem de temporariamente sair do caminho."),
    (114, 2, "CRIATIVIDADE_REAL", "Antoni Gaudí passou os últimos 15 anos da sua vida exclusivamente na construção da Sagrada Família — não tinha casa, dormia no estaleiro. Quando o atropelou um eléctrico, ninguém o reconheceu como o arquitecto mais famoso de Barcelona porque andava vestido como um mendigo. A obra consumiu a persona."),
    (114, 3, "CRIATIVIDADE_REAL", "O haiku japonês opera por 'ma' e 'kigo' — espaço e uma palavra de estação. Não descreve — yuxtapõe. Coloca dois elementos sem ligação explícita e deixa o leitor criar a ligação. A criatividade mais eficiente não preenche o espaço — cria as condições para que o leitor o preencha com a sua própria vida."),
    (114, 4, "CRIATIVIDADE_REAL", "🧵 FIO: Ego dissolution, Gaudí, haiku. O que é que os três revelam sobre o que a criatividade exige de ti?"),

    (115, 1, "CRIATIVIDADE_REAL", "O 'slow hunch' de Steven Johnson: as grandes ideias raramente chegam como relâmpagos — incubam durante anos ou décadas como 'hunches' vagos que gradualmente se conectam a outros hunches. Darwin tinha a ideia central da evolução meses antes de a escrever; precisou de anos de observação para ter confiança nela."),
    (115, 2, "CRIATIVIDADE_REAL", "Os artistas de jazz improvisam dentro de estruturas harmónicas rígidas — acordes, progressões, tempos. A liberdade criativa não é ausência de estrutura; é domínio tão profundo da estrutura que ela desaparece e o que fica é a expressão. Primeiro a técnica; depois a libertação da técnica."),
    (115, 3, "CRIATIVIDADE_REAL", "Emily Dickinson publicou apenas 10 poemas em vida. Escreveu 1800. Não escrevia para publicar — escrevia para pensar. A criatividade como prática privada de conhecimento tem uma qualidade diferente da criatividade como produção para audiência. Qual dos dois produz o teu melhor trabalho?"),
    (115, 4, "CRIATIVIDADE_REAL", "🧵 FIO: Slow hunch, jazz, Emily Dickinson. O que é que os três revelam sobre a relação entre criatividade e audiência?"),

    (116, 1, "CRIATIVIDADE_REAL", "O 'remote associates test' de Mednick mede criatividade através da capacidade de encontrar uma palavra que conecte três palavras aparentemente sem relação. Os mais criativos têm associações semânticas mais largas e redes de memória mais densas — não mais inteligência, mais conectividade."),
    (116, 2, "CRIATIVIDADE_REAL", "Coco Chanel redesenhou a moda feminina num único gesto: tirou as roupas dos corpos das mulheres e deu-lhes espaço para se mover. A criatividade como remoção em vez de adição. O design mais radical muitas vezes subtrai o que todos os outros estavam a acrescentar."),
    (116, 3, "CRIATIVIDADE_REAL", "William Blake gravava os seus poemas e ilustrações no mesmo cobre, imprimia-os à mão e pintava cada cópia individualmente. Cada exemplar era único. Recusava separar palavra de imagem, produção de criação. A visão integrada de um processo como indivisível é ela própria uma declaração estética."),
    (116, 4, "CRIATIVIDADE_REAL", "🧵 FIO: Remote associates, Chanel, William Blake. O que é que os três revelam sobre onde está o gesto criativo decisivo?"),

    (117, 1, "CRIATIVIDADE_REAL", "Os estudos de criatividade em crianças mostram que o pico de pensamento divergente ocorre aos 5 anos e declina progressivamente com a escolarização. Não porque as escolas sejam más — porque ensinam que as perguntas têm respostas certas. O pensamento criativo requer tolerância à ambiguidade que a educação formal corrói sistematicamente."),
    (117, 2, "CRIATIVIDADE_REAL", "Wassily Kandinsky foi o primeiro artista a pintar abstracção pura — e foi acidente. Voltou ao estúdio ao entardecer e viu uma pintura sua de cabeça para baixo que lhe pareceu extraordinariamente bela. Quando a endireitou, reconheceu o motivo e perdeu o interesse. A estranheza do ângulo errado revelou o que o ângulo certo escondia."),
    (117, 3, "CRIATIVIDADE_REAL", "O filósofo Nelson Goodman propôs que a arte 'exemplifica' — não representa, não descreve, mas incorpora e demonstra uma propriedade. Uma pintura vermelha não fala sobre vermelho — é uma instância de vermelho. A criatividade como criação de instâncias, não de representações."),
    (117, 4, "CRIATIVIDADE_REAL", "🧵 FIO: Pensamento divergente em crianças, Kandinsky, Goodman. O que é que os três revelam sobre o que a escola e o contexto fazem à tua criatividade?"),

    (118, 1, "CRIATIVIDADE_REAL", "O conceito de 'Adjacent Possible' de Stuart Kauffman: em qualquer momento, o universo de possibilidades abertas é definido pelo que já existe. Cada inovação abre novas adjacências que antes eram inalcançáveis. Não podes chegar ao futuro distante — só ao próximo passo possível. A criatividade radical é sempre incremental."),
    (118, 2, "CRIATIVIDADE_REAL", "Ursula K. Le Guin recusou categorizar os seus romances como ficção científica — preferia 'thought experiments'. Cada livro testava uma hipótese social numa configuração impossível: e se não houvesse género? e se houvesse dois eus? A ficção como laboratório de ideias que o mundo real não autoriza."),
    (118, 3, "CRIATIVIDADE_REAL", "O ceramista Bernard Leach passava semanas em Japão a aprender técnicas que não usava directamente — absorvia a filosofia do material, da imperfeição, do acidente útil. Trazia de volta não técnicas mas uma relação diferente com o processo de criar. A influência que transforma não é nunca a que imitas."),
    (118, 4, "CRIATIVIDADE_REAL", "🧵 FIO: Adjacent Possible, Le Guin, Bernard Leach. O que é que os três revelam sobre como a criatividade expande o espaço de possibilidades?"),

    (119, 1, "CRIATIVIDADE_REAL", "O 'defamiliarization' de Viktor Shklovsky — o objectivo da arte é tornar o familiar estranho para que seja visto de novo. A percepção automatizada é o inimigo do pensamento criativo. Quando vês as coisas como sempre foram, deixaste de as ver. A arte como instrumento de atenção renovada."),
    (119, 2, "CRIATIVIDADE_REAL", "Mozart compunha de cabeça e copiava depois para papel sem correcções — a partitura era sempre a versão final. Beethoven tinha cadernos de rascunho com centenas de variações de cada tema. Dois génios com processos opostos a produzir obras imortais. O processo não define a qualidade — a intensidade do processo define."),
    (119, 3, "CRIATIVIDADE_REAL", "O 'wabi-sabi' japonês celebra a beleza do imperfeito, do incompleto, do efémero. Uma chávena de chá com uma fissura é mais bela do que uma intacta porque a fissura conta uma história. A criatividade que aceita e incorpora o acidente produz obras que a perfeição técnica não consegue."),
    (119, 4, "CRIATIVIDADE_REAL", "🧵 FIO: Defamiliarization, Mozart vs Beethoven, wabi-sabi. O que é que os três revelam sobre a relação entre processo, imperfeição e obra final?"),

    (120, 1, "CRIATIVIDADE_REAL", "O 'impostor syndrome' criativo tem uma versão inversa — o 'Dunning-Kruger criativo': os que produzem menos frequentemente acreditam ser mais originais; os que produzem mais percebem melhor até que ponto são derivados. A quantidade de produção é o melhor antídoto para a ilusão de originalidade."),
    (120, 2, "CRIATIVIDADE_REAL", "Os fotógrafos de rua Henri Cartier-Bresson e Garry Winogrand tinham abordagens opostas. Cartier-Bresson esperava horas pelo 'decisive moment'. Winogrand fotografava tudo — morreu com 300.000 fotos por revelar. Dois modelos de criatividade: curadoria vs abundância. A maioria dos criadores precisa de mais abundância antes de poder curar."),
    (120, 3, "CRIATIVIDADE_REAL", "James Joyce escreveu 'Ulysses' ao longo de 7 anos, mudando radicalmente de estilo a cada capítulo — cada um era um experimento com uma forma diferente de linguagem. O romance é simultaneamente o produto e o diário de aprendizagem de como escrever o romance. A obra e o crescimento são o mesmo processo."),
    (120, 4, "CRIATIVIDADE_REAL", "🧵 FIO: Impostor criativo invertido, Cartier-Bresson vs Winogrand, Joyce. O que é que os três revelam sobre a relação entre quantidade, qualidade e crescimento criativo?"),

    (121, 1, "CRIATIVIDADE_REAL", "Paul McCartney acordou com a melodia de 'Yesterday' completa na cabeça. Passou semanas a perguntar às pessoas se a conheciam, convencido de que a havia ouvido algures. A fronteira entre memória e composição é permeável. O cérebro criativo não distingue claramente entre encontrar e inventar."),
    (121, 2, "CRIATIVIDADE_REAL", "O conceito de 'beginner's mind' do Zen aplica-se directamente à criatividade: quando chegas a um domínio sem pressupostos, vês possibilidades que os especialistas já não conseguem ver. Os maiores saltos criativos frequentemente vêm de outsiders — não porque sejam mais inteligentes, mas porque não sabem o que é 'impossível'."),
    (121, 3, "CRIATIVIDADE_REAL", "Italo Calvino escreveu 'Se numa noite de inverno um viajante' — um romance em que o leitor é a personagem principal. A forma é a mensagem: a criatividade que questiona a relação entre criador, obra e receptor. A ruptura mais radical não é de conteúdo; é de quem é o sujeito da experiência criativa."),
    (121, 4, "CRIATIVIDADE_REAL", "🧵 FIO: McCartney, beginner's mind, Calvino. O que é que os três revelam sobre onde começa e acaba a tua criatividade?"),

    (122, 1, "CRIATIVIDADE_REAL", "O 'prototyping' em design: criar versões rápidas e imperfeitas cedo para testar hipóteses é mais eficaz do que planear longamente antes de criar. O erro cedo é barato; o erro tarde é caro. A maioria das pessoas planeia para evitar erros; os melhores criadores planeiam para encontrar os erros mais cedo."),
    (122, 2, "CRIATIVIDADE_REAL", "Oskar Schlemmer criava no Bauhaus figuras humanas geométricas — os 'Triadic Ballet' performers eram corpos transformados em esferas, cones, cilindros. O objectivo não era desumanizar — era libertar o movimento da psicologia individual para revelar o movimento puro. Às vezes a abstracção revela mais humanidade do que o realismo."),
    (122, 3, "CRIATIVIDADE_REAL", "Richard Feynman desenhava diagramas para cada problema de física que encontrava — mesmo quando os diagramas eram 'errados' pela notação convencional. Os 'diagramas de Feynman' tornaram-se a representação padrão da física de partículas. A linguagem nova que crias para pensar pode tornar-se a linguagem que outros usam para ver."),
    (122, 4, "CRIATIVIDADE_REAL", "🧵 FIO: Prototyping, Schlemmer, Feynman. O que é que os três revelam sobre a criatividade como linguagem de pensamento, não só de expressão?"),

    (123, 1, "CRIATIVIDADE_REAL", "O 'creative destruction' de Schumpeter em economia — a inovação não melhora o que existe; destrói-o e substitui por algo novo. O tear mecânico não melhorou os teares manuais — eliminou-os. A criatividade que transforma realmente não é aditiva; é destrutiva do anterior."),
    (123, 2, "CRIATIVIDADE_REAL", "Sun Ra era músico de jazz que afirmava ser de Saturno. A persona absurda era deliberada — criava espaço conceptual para música que não cabia em nenhuma categoria existente. Por vezes a criatividade mais radical requer uma ficção de identidade que a autorize."),
    (123, 3, "CRIATIVIDADE_REAL", "A escritora Lydia Davis publica contos que têm uma frase. Não como exercício de minimalismo — como exploração do que um conto precisa de ter para ser conto. A redução ao essencial revela a estrutura. O mais criativo pode ser o que mostra quanto se pode remover e o núcleo ainda persistir."),
    (123, 4, "CRIATIVIDADE_REAL", "🧵 FIO: Schumpeter, Sun Ra, Lydia Davis. O que é que os três revelam sobre o que a criatividade genuína exige que abandones?"),

    (124, 1, "CRIATIVIDADE_REAL", "O 'cathedral thinking' — pensar em projectos que demorarão mais do que a tua vida a completar. Exige uma relação com a criatividade radicalmente diferente da cultura de resultados imediatos. Os construtores da Sagrada Família trabalham num projecto iniciado em 1882. A relação com a obra muda quando sabes que não verás o fim."),
    (124, 2, "CRIATIVIDADE_REAL", "Agnes Martin pintava grades horizontais repetitivas em telas de metro e meio. Superficialmente monótonas, na presença física são profundamente emocionais. Dizia que pintava 'sentimentos que não têm nome'. A criatividade como tentativa de representar o que a linguagem não consegue."),
    (124, 3, "CRIATIVIDADE_REAL", "Os gregos antigos não tinham uma palavra separada para 'criatividade' — tinham 'techne' (artesanato), 'poiesis' (fazer) e 'mimesis' (imitação). A ideia de criatividade ex nihilo — do nada — é uma invenção relativamente moderna. Para os gregos, todo o fazer era combinação de elementos existentes. Talvez a originalidade absoluta seja sempre uma ilusão útil."),
    (124, 4, "CRIATIVIDADE_REAL", "🧵 FIO: Cathedral thinking, Agnes Martin, techne grega. O que é que os três revelam sobre o que significa criar algo verdadeiramente novo?"),

    (125, 1, "CRIATIVIDADE_REAL", "O músico Brian Eno inventou a 'Oblique Strategies' — 100 cartões com instruções paradoxais para usar quando o processo criativo bloqueia: 'Honra o teu erro como uma intenção oculta', 'Age de modo consistente com os teus sonhos', 'Muda de instrumento papel'. A criatividade bloqueada não precisa de mais esforço — precisa de outra porta."),
    (125, 2, "CRIATIVIDADE_REAL", "Nikola Tesla afirmava construir e testar mentalmente as suas invenções antes de construir fisicamente — podia 'correr' protótipos mentais durante semanas. As simulações mentais eram tão detalhadas que detectavam problemas que os protótipos físicos depois confirmavam. A imaginação como laboratório funcional."),
    (125, 3, "CRIATIVIDADE_REAL", "A artista Yoko Ono publicou 'Grapefruit' em 1964 — um livro de instruções para obras que existiam apenas se o leitor as executasse: 'Pega numa tela. Faz um buraco no centro.' A criatividade transferida para o receptor. A obra mais radical pode ser a que o artista não cria."),
    (125, 4, "CRIATIVIDADE_REAL", "🧵 FIO: Eno, Tesla, Yoko Ono. O que é que os três revelam sobre onde acontece realmente a criatividade?"),

    (126, 1, "CRIATIVIDADE_REAL", "Os estudos de 'divergent thinking' mostram que adultos que beberam moderadamente têm melhor performance em associações remotas do que sóbrios. Não porque o álcool 'liberta' — porque reduz a inibição de associações que o córtex pré-frontal normalmente filtra como 'irrelevantes'. A inibição que te protege do ridículo também te protege da originalidade."),
    (126, 2, "CRIATIVIDADE_REAL", "O arquitecto Buckminster Fuller dormia apenas 30 minutos de 6 em 6 horas durante anos — o 'Dymaxion sleep'. Mais tarde admitiu que quando voltou ao sono normal a sua criatividade não diminuiu, mas a sua sociabilidade melhorou. O trade-off que assumimos existir entre produção e vida pode ser uma narrativa, não um facto."),
    (126, 3, "CRIATIVIDADE_REAL", "A escritora Clarice Lispector escrevia em estados próximos da transe — e os seus textos parecem vindos de outro lugar. Dizia que o pensamento chegava antes das palavras e que o seu trabalho era não o distorcer ao escrever. A criatividade como recepção mais do que como produção."),
    (126, 4, "CRIATIVIDADE_REAL", "🧵 FIO: Divergent thinking, Bucky Fuller, Clarice Lispector. O que é que os três revelam sobre os estados mentais que permitem criatividade?"),

    (127, 1, "CRIATIVIDADE_REAL", "O 'scenius' de Brian Eno vs o 'genius' individual: a maioria das revoluções criativas não são obra de um génio isolado mas de uma cena — um grupo de pessoas num lugar e tempo específico que se fertilizam mutuamente. A Florença do Renascimento, a Paris dos anos 20, o Silicon Valley dos 70. A genialidade é muitas vezes colectiva e contextual."),
    (127, 2, "CRIATIVIDADE_REAL", "O poeta Fernando Pessoa escrevia cartas longas a si próprio assinadas com os seus heterónimos — debate filosófico entre personalidades que criara. Usava a ficção de outros eus para pensar o que o eu real não conseguia. A criatividade como criação de interlocutores."),
    (127, 3, "CRIATIVIDADE_REAL", "O neurocientista Semir Zeki descobriu que ver arte bela activa as mesmas áreas cerebrais que ver a pessoa amada — o córtex orbito-frontal medial. A beleza não é um juízo intelectual; é uma experiência visceral com substrato neurológico idêntico ao amor. Criar beleza é criar amor em quem recebe."),
    (127, 4, "CRIATIVIDADE_REAL", "🧵 FIO: Scenius, Pessoa, Zeki. O que é que os três revelam sobre a criatividade como fenómeno colectivo e como experiência íntima?"),

    (128, 1, "CRIATIVIDADE_REAL", "O músico John Coltrane praticava saxofone entre 12 a 17 horas por dia durante períodos de desenvolvimento intenso. Não por disciplina masoquista — por compulsão. A linha entre prática intensa e obsessão saudável é fina; a diferença é se cresce ou se repete."),
    (128, 2, "CRIATIVIDADE_REAL", "As cavernas de Lascaux têm pinturas de 17.000 anos com uma particularidade: os artistas pintaram os animais nas protuberâncias naturais da pedra para criar tridimensionalidade. Não trabalharam apesar das imperfeições da superfície — trabalharam com elas. O contexto como colaborador criativo."),
    (128, 3, "CRIATIVIDADE_REAL", "Paul Valéry disse que um poema nunca está terminado — apenas abandonado. A distinção é importante: o que chamamos de obra final é o momento em que decidiste parar, não o momento em que ficou completo. Toda a obra carrega dentro de si todas as versões que não foram."),
    (128, 4, "CRIATIVIDADE_REAL", "🧵 FIO: Coltrane, Lascaux, Valéry. O que é que os três revelam sobre a relação entre processo, material e a decisão de parar?"),

    # =========================================================================
    # CATEGORIA 7: MORTE_E_SENTIDO — o que a finitude revela (129-148)
    # =========================================================================

    (129, 1, "MORTE_E_SENTIDO", "Os Epicuristas tinham um argumento elegante contra o medo da morte: antes de nasceres, não existias, e isso não te incomodava. Depois de morreres, não existirás, e também não poderás sofrer com isso. O medo da morte é o medo de algo que não podes experienciar — é logicamente incoerente."),
    (129, 2, "MORTE_E_SENTIDO", "Os Aztecas tinham uma cosmologia em que o sol precisava de ser alimentado com sacrifício humano diário para nascer. Não como crueldade — como responsabilidade cósmica. A humanidade era corresponsável pela continuação do mundo. O sentido vinha de ser necessário à persistência do cosmos."),
    (129, 3, "MORTE_E_SENTIDO", "A 'terror management theory' em psicologia: grande parte do comportamento humano é inconscientemente motivado pelo medo da morte — o consumo, o status, a crença religiosa, o narcisismo, o tribalismo. Quando se lembra às pessoas que são mortais, tornam-se mais conservadoras, mais tribais, mais propensas a defender o in-group. A morte é o motor silencioso da cultura."),
    (129, 4, "MORTE_E_SENTIDO", "🧵 FIO: Epicuristas, Aztecas, terror management. O que é que os três revelam sobre como o facto da morte molda o que consideras ter sentido?"),

    (130, 1, "MORTE_E_SENTIDO", "Quando Heidegger cunhou 'Sein-zum-Tode' — ser-para-a-morte — não estava a dizer que devemos obcecarnos com o fim. Dizia que a morte é o único evento verdadeiramente pessoal — não posso morrer por ti nem tu por mim. A mortalidade é o que torna a existência radicalmente individual. O que não pode ser partilhado define o que é teu."),
    (130, 2, "MORTE_E_SENTIDO", "Os Dia de los Muertos mexicanos não celebram a morte — celebram a continuidade. Os mortos voltam uma vez por ano, há flores, comida favorita, fotos. A morte não é o fim da relação; é uma mudança no modo da relação. A fronteira entre vivos e mortos é permeável e gerível ritualmente."),
    (130, 3, "MORTE_E_SENTIDO", "Elizabeth Kübler-Ross descreveu os cinco estágios do luto — negação, raiva, negociação, depressão, aceitação — como um modelo descritivo, nunca prescritivo. O que a cultura fez foi transformar um mapa em receita: o luto 'correcto' passa por esta sequência. O luto real não segue sequências — é não-linear, recursivo, pessoal."),
    (130, 4, "MORTE_E_SENTIDO", "🧵 FIO: Heidegger, Dia de los Muertos, Kübler-Ross. O que é que os três revelam sobre a relação entre morte e individualidade?"),

    (131, 1, "MORTE_E_SENTIDO", "O filósofo Albert Camus colocou a questão central da filosofia assim: 'Existe apenas um problema filosófico verdadeiramente sério — o suicídio.' Se a vida não tem sentido intrínseco, por que continuar? A resposta de Camus — a revolta — não é optimismo. É a recusa de ceder a um universo absurdo enquanto o vives plenamente."),
    (131, 2, "MORTE_E_SENTIDO", "Os soldados que sobreviveram a guerras têm consistentemente mais altas taxas de perturbação por crescimento pós-traumático do que de PTSD crónico. A proximidade da morte não destrói necessariamente o sentido — pode criá-lo. O que ameaça a vida clarifica o que na vida importa."),
    (131, 3, "MORTE_E_SENTIDO", "Tolstói escreveu 'A Morte de Ivan Ilyich' sobre um homem que só percebe que não viveu a vida que queria enquanto morre. A boa vida não é longa — é examinada. Sócrates disse o mesmo 2000 anos antes. A filosofia ocidental tem uma obsessão com esta questão porque a resposta elude quase toda a gente."),
    (131, 4, "MORTE_E_SENTIDO", "🧵 FIO: Camus, crescimento pós-traumático, Tolstói. O que é que os três revelam sobre a relação entre mortalidade e significado?"),

    (132, 1, "MORTE_E_SENTIDO", "Os Fenícios inventaram o alfabeto. Os Gregos pegaram nele e adicionaram vogais. Os Romanos adaptaram o grego. Tu estás a ler estas palavras porque pessoas mortas há 3000 anos desenvolveram ferramentas que não precisavam para a sua sobrevivência imediata. A mortalidade individual é compatível com a imortalidade cultural."),
    (132, 2, "MORTE_E_SENTIDO", "Viktor Frankl sobreviveu a Auschwitz e concluiu que o último das liberdades humanas é a liberdade de escolher a atitude perante qualquer conjunto de circunstâncias. Não o que acontece — como respondes ao que acontece. O sentido não é dado pelo mundo; é atribuído pelo sujeito."),
    (132, 3, "MORTE_E_SENTIDO", "A 'via negativa' em teologia: Deus não pode ser descrito pelo que É — apenas pelo que NÃO É. O mesmo princípio em epistemologia: sabemos mais sobre o que não sabemos do que sobre o que sabemos. Aplicado ao sentido: às vezes é mais honesto saber o que não te dá sentido do que ter certeza sobre o que dá."),
    (132, 4, "MORTE_E_SENTIDO", "🧵 FIO: Alfabeto feníco, Frankl, via negativa. O que é que os três revelam sobre como construir sentido dentro da finitude?"),

    (133, 1, "MORTE_E_SENTIDO", "Nos primeiros séculos do Cristinaismo, os monges do deserto egípcio praticavam 'melete thanatou' — meditação na morte — como prática central. Não morbidez: claridade. Aquilo que os teus bisnetos não saberão de ti em 100 anos raramente é o que te parece importante hoje. A escala temporal da morte relativiza a urgência de quase tudo."),
    (133, 2, "MORTE_E_SENTIDO", "O anthropólogo Ernest Becker ganhou o Pulitzer em 1974 com 'The Denial of Death' — o argumento de que a civilização inteira é uma elaborada negação colectiva da mortalidade. A religião, a arte, a política, o amor romântico — todos sistemas para sentirmo-nos mais importantes do que a biologia garante que somos."),
    (133, 3, "MORTE_E_SENTIDO", "Os Budistas praticam 'maranasati' — mindfulness da morte — contemplando cadáveres em diferentes estádios de decomposição. O objectivo não é chocar — é dessensibilizar o apego ao corpo até que a leveza natural da existência fique acessível. O que parece macabro pode ser a prática mais libertadora."),
    (133, 4, "MORTE_E_SENTIDO", "🧵 FIO: Monges do deserto, Becker, maranasati. O que é que os três revelam sobre como a cultura usa a morte para te controlar?"),

    (134, 1, "MORTE_E_SENTIDO", "Os Epicuristas criavam comunidades deliberadas — jardins onde viviam juntos, comiam simplesmente, debatiam filosofia. A boa vida era comunitária e modesta, não individual e ambiciosa. O sentido não era conquistado — era cultivado em conjunto com pessoas escolhidas."),
    (134, 2, "MORTE_E_SENTIDO", "Spinoza foi excomungado pela comunidade judaica de Amesterdão aos 23 anos — o cherem mais severo registado, sem possibilidade de perdão ou reconciliação. Continuou a filosofar. Dizia que Deus e Natureza eram a mesma coisa — uma posição que o tornava ateísta para os teístas e teísta para os ateístas. O exílio como condição da honestidade intelectual."),
    (134, 3, "MORTE_E_SENTIDO", "A 'logoterapia' de Frankl baseia-se na premissa de que o desejo de sentido é a motivação primária humana — acima do prazer (Freud) ou do poder (Adler). Quando o sentido falta, a depressão e a compulsão preenchem o vazio. O que chamas de vícios pode ser tentativas de preencher ausências de sentido."),
    (134, 4, "MORTE_E_SENTIDO", "🧵 FIO: Epicuristas comunitários, Spinoza, logoterapia. O que é que os três revelam sobre onde encontras sentido — dentro, fora, ou entre?"),

    (135, 1, "MORTE_E_SENTIDO", "Em cosmologia, o 'heat death' do universo é o estado final de máxima entropia — onde toda a energia está uniformemente distribuída e nada pode acontecer. É o fim de toda a complexidade, vida, pensamento. Toda a beleza e significado do universo existe dentro de um parêntesis entre o Big Bang e o calor morto. A vida é o universo a experienciar-se antes do fim."),
    (135, 2, "MORTE_E_SENTIDO", "Os Estoicos distinguiam entre 'bem' e 'preferível'. Saúde, riqueza, reputação não eram bens — eram 'preferíveis'. A única coisa genuinamente boa era a virtude. Esta distinção não é semântica — é a diferença entre uma vida que colapsa quando perde os preferíveis e uma que não."),
    (135, 3, "MORTE_E_SENTIDO", "O psicólogo Irvin Yalom identificou quatro preocupações existenciais centrais: morte, liberdade, isolamento, sem sentido. Não são patologias a tratar — são condições da existência com as quais se aprende a viver. A terapia mais honesta não resolve estas questões; ajuda a habitá-las com menos ansiedade."),
    (135, 4, "MORTE_E_SENTIDO", "🧵 FIO: Heat death, Estoicos, Yalom. O que é que os três revelam sobre como criar sentido sabendo que nada dura?"),

    (136, 1, "MORTE_E_SENTIDO", "O 'Phantom of the Living' — estudos do século XIX sobre aparições de pessoas ainda vivas — revelou que frequentemente as pessoas 'apareciam' a familiares em momentos de crise a distâncias grandes. A explicação moderna: a mente cria representações tão vívidas dos ausentes que se tornam experiencialmente indistinguíveis de percepções reais. Os mortos que vivem em nós não são metáfora."),
    (136, 2, "MORTE_E_SENTIDO", "Montaigne começou os seus Ensaios como exercícios de preparação para a morte — para pensar o que pensava sobre tudo antes que fosse tarde. Tornou-se o criador do ensaio moderno. O espaço entre o não querer morrer e o aceitar a morte é onde a escrita mais honesta mora."),
    (136, 3, "MORTE_E_SENTIDO", "Os Hadzabe da Tanzânia — um dos últimos grupos de caçadores-recolectores — não têm rituais elaborados em torno da morte. Enterram os mortos, fazem luto por um dia, e retomam a vida. Sem acumulação de bens, sem legados, sem imortalidade simbólica — a morte é simples. A complexidade do luto moderno pode ser proporcional à complexidade das vidas que não foram vividas."),
    (136, 4, "MORTE_E_SENTIDO", "🧵 FIO: Phantoms of the living, Montaigne, Hadzabe. O que é que os três revelam sobre o espaço que os mortos ocupam nos vivos?"),

    (137, 1, "MORTE_E_SENTIDO", "O 'Laughing Death' — kuru — era uma doença fatal que afectava os Fore da Papua Nova Guiné que se transmitia por práticas funerárias de consumo dos mortos. O luto tinha literalmente o poder de matar. A relação com os mortos não é apenas emocional — é corporal, biológica, física."),
    (137, 2, "MORTE_E_SENTIDO", "Sócrates passou o último dia de vida a debater a imortalidade da alma com os amigos — não com angústia, mas com curiosidade filosófica genuína. Não porque acreditasse certamente na imortalidade — mas porque a incerteza não justificava o medo. A morte como o último problema filosófico interessante."),
    (137, 3, "MORTE_E_SENTIDO", "O 'mortality salience' em psicologia: quando se lembra às pessoas que são mortais, tornam-se temporariamente mais criativas, mais generosas e mais propensas a tomar riscos significativos. O lembrete da morte activa o que é genuinamente importante. Algumas culturas institucionalizaram este lembrete; a modernidade ocidental faz o oposto."),
    (137, 4, "MORTE_E_SENTIDO", "🧵 FIO: Kuru, Sócrates, mortality salience. O que é que os três revelam sobre o poder de usar o facto da morte como instrumento de vida?"),

    (138, 1, "MORTE_E_SENTIDO", "O conceito japonês de 'mono no aware' — a patética beleza das coisas — é a melancolia suave gerada pela percepção da impermanência. As flores de cerejeira são belas precisamente porque duram uma semana. Se durassem para sempre, seriam mobília. A brevidade é constitutiva da beleza, não um defeito dela."),
    (138, 2, "MORTE_E_SENTIDO", "Os Maori da Nova Zelândia têm o 'whakapapa' — a genealogia que conecta cada pessoa aos seus ancestrais e ao cosmos. A identidade individual é sempre posicionada dentro de uma cadeia de vivos e mortos. Não és apenas tu; és o elo atual de uma corrente. A responsabilidade perante os mortos e os ainda não nascidos é constitutiva do self."),
    (138, 3, "MORTE_E_SENTIDO", "Hannah Arendt escreveu sobre 'natalidade' — o início, o facto de cada pessoa ser um novo começo no mundo — como o contrapeso filosófico à mortalidade. Heidegger via a existência através da morte; Arendt via-a através do nascimento. São duas gramáticas existenciais distintas com implicações radicalmente diferentes."),
    (138, 4, "MORTE_E_SENTIDO", "🧵 FIO: Mono no aware, whakapapa, Arendt. O que é que os três revelam sobre a beleza que só existe por causa do fim?"),

    (139, 1, "MORTE_E_SENTIDO", "Os investigadores que estudam 'near death experiences' encontraram consistências transculturais: túnel, luz, revisão de vida, sensação de paz. Não provam nada sobre o que está 'do outro lado' — mas revelam o que o cérebro produz quando deixa de funcionar normalmente. O que chamamos de 'morte' pode ser um processo, não um momento."),
    (139, 2, "MORTE_E_SENTIDO", "Blaise Pascal, matemático e teólogo do século XVII, escreveu: 'O silêncio eterno destes espaços infinitos apavora-me.' Não o vazio — o silêncio. A experiência do cosmos como radicalmente indiferente à existência humana é moderna: antes do telescópio, os céus eram habitados por Deus e não eram silenciosos."),
    (139, 3, "MORTE_E_SENTIDO", "Os Celtas acreditavam que a alma levava 3 dias a separar-se do corpo depois da morte — pelo que não se enterrava antes do terceiro dia. O período de wake era também um período de acompanhamento — a família ficava com o morto para facilitar a transição. A morte como processo que requer acompanhamento, não como evento pontual."),
    (139, 4, "MORTE_E_SENTIDO", "🧵 FIO: Near death experiences, Pascal, Celtas. O que é que os três revelam sobre a fronteira entre vida e morte como processo em vez de linha?"),

    (140, 1, "MORTE_E_SENTIDO", "O filósofo Derek Parfit argumentou que se a identidade pessoal é uma ilusão — se não há um 'eu' que persiste — então a morte é menos aterradora do que parece. Em cada momento já 'morreste' no sentido de que o self de há 10 anos não existe mais. Morrer é apenas a versão final de um processo contínuo."),
    (140, 2, "MORTE_E_SENTIDO", "A cultura de hospice moderna — cuidado paliativo — foi em grande parte criada por Cicely Saunders, que argumentou que a medicina tratava a morte como falha em vez de como parte da vida. A 'boa morte' é possível; requer presença, não ausência de dor a todo o custo. Morrer bem é uma competência que a medicina moderna perdeu e está a redescobrir."),
    (140, 3, "MORTE_E_SENTIDO", "O físico Enrico Fermi, sabendo que tinha cancro terminal, disse aos amigos: 'Espero poder sentir interesse nisto.' A curiosidade como postura perante o próprio fim. Não bravura — interesse genuíno. A vida intelectual honesta não tem excepções para os factos inconvenientes."),
    (140, 4, "MORTE_E_SENTIDO", "🧵 FIO: Parfit, Cicely Saunders, Fermi. O que é que os três revelam sobre como a relação com a morte molda a qualidade do que resta de vida?"),

    (141, 1, "MORTE_E_SENTIDO", "O Talmude diz: 'Quem salva uma vida salva um mundo inteiro.' A lógica inversa: cada morte é a perda de um mundo inteiro — de uma perspectiva única e irrepetível sobre a realidade. O que se perde quando alguém morre não é uma vida — é um universo de experiência que existia apenas dentro desse organismo."),
    (141, 2, "MORTE_E_SENTIDO", "Frida Kahlo dizia que pintava a si própria porque era o tema que conhecia melhor. Mas pintava-se sempre a bordar — ferida, dividida, sofrendo. A auto-representação como testemunho de algo que de outro modo seria privado e invisível. A arte como recusa de que o sofrimento pessoal fique sem testemunha."),
    (141, 3, "MORTE_E_SENTIDO", "Os Stoicos praticavam 'sympatheia' — a ideia de que todos os seres estão interligados numa teia cósmica. A morte de qualquer coisa não é separação — é transformação dentro do sistema. O átomo que eras foi estrela antes de ser célula. Serás outra coisa depois de deixares de ser pessoa."),
    (141, 4, "MORTE_E_SENTIDO", "🧵 FIO: Talmude, Kahlo, Stoicos e sympatheia. O que é que os três revelam sobre o que se perde e o que persiste quando alguém morre?"),

    (142, 1, "MORTE_E_SENTIDO", "O médico e escritor Atul Gawande escreveu 'Being Mortal' depois de perceber que a medicina moderna estava óptima a adiar a morte e péssima a ajudar as pessoas a morrer bem. A questão não era 'quanto tempo?' mas 'que vida queres ter no tempo que tens?' São perguntas radicalmente diferentes com respostas radicalmente diferentes."),
    (142, 2, "MORTE_E_SENTIDO", "Os Egípcios antigos acreditavam que o coração era pesado após a morte contra a pena de Maat — a deusa da verdade e da justiça. Se o coração pesasse mais do que a pena, seria devorado. O juízo era sobre a leveza — não sobre grandes actos heróicos, mas sobre ter vivido sem o peso de acções injustas acumuladas."),
    (142, 3, "MORTE_E_SENTIDO", "Albert Camus morreu num acidente de carro aos 46 anos com um bilhete de comboio no bolso — tinha mudado de planos na última hora. No carro encontraram um manuscrito inacabado: 'O Primeiro Homem'. Os criadores que morrem deixam sempre trabalho por terminar. A obra nunca está acabada — apenas o criador."),
    (142, 4, "MORTE_E_SENTIDO", "🧵 FIO: Gawande, pesagem do coração egípcio, Camus. O que é que os três revelam sobre o que define uma boa vida vista do seu fim?"),

    (143, 1, "MORTE_E_SENTIDO", "Os Dinka do Sudão do Sul têm uma tradição em que o chefe tribal, quando se torna demasiado velho para governar, é enterrado vivo — voluntariamente, em cerimónia pública, rodeado pela aldeia. Não como sacrifício — como recusa de que o enfraquecimento do líder enfraqueça a comunidade. A morte voluntária no momento certo como acto supremo de serviço."),
    (143, 2, "MORTE_E_SENTIDO", "O filósofo William James identificou dois tipos de experiência religiosa: a 'healthy-minded' — que ignora o mal e foca a luz — e a 'sick soul' — que não consegue ignorar o sofrimento e a morte. James argumentou que a sick soul, apesar de mais dolorosa, tem um contacto mais honesto com a realidade."),
    (143, 3, "MORTE_E_SENTIDO", "O neurocientista Sam Harris: 'A morte é a grande igualadora não porque morremos todos mas porque morrer é a única experiência que não podes comparar com a de ninguém.' Toda a sabedoria sobre a morte é de sobreviventes de quase-morte ou de observadores de mortes alheias. O conhecimento directo é radicalmente inacessível."),
    (143, 4, "MORTE_E_SENTIDO", "🧵 FIO: Dinka, William James, Sam Harris. O que é que os três revelam sobre a relação entre honestidade e a aceitação da morte?"),

    (144, 1, "MORTE_E_SENTIDO", "Os estudos de 'post-traumatic growth' — crescimento pós-traumático — mostram que a maioria das pessoas que experiencia trauma grave reporta mudanças positivas duradouras: relações mais profundas, novas possibilidades, força pessoal, espiritualidade, apreciação pela vida. O sofrimento não garante crescimento; mas o crescimento genuíno raramente acontece sem sofrimento."),
    (144, 2, "MORTE_E_SENTIDO", "Boécio escreveu 'A Consolação da Filosofia' na prisão, à espera de execução por traição — acusação que provavelmente era falsa. A Filosofia aparece-lhe como uma mulher e debate com ele a fortuna, o bem, e o livre-arbítrio. A sua resposta ao desastre injusto foi trabalho filosófico. A criação intelectual como acto de dignidade perante o absurdo."),
    (144, 3, "MORTE_E_SENTIDO", "A teoria da 'mortality salience' prediz que quando pensamos na morte, valorizamos mais o in-group e desumanizamos o out-group. Mas há uma excepção: pessoas com alta auto-estima baseada em valores universais — em vez de em identidade grupal — respondem à mortalidade com mais abertura ao diferente. A base do self determina como a morte o afecta."),
    (144, 4, "MORTE_E_SENTIDO", "🧵 FIO: Post-traumatic growth, Boécio, mortality salience e auto-estima. O que é que os três revelam sobre o que determina se a adversidade te abre ou te fecha?"),

    (145, 1, "MORTE_E_SENTIDO", "O Eclesiastes começa: 'Vaidade das vaidades, tudo é vaidade.' É o texto mais honestamente niilista da Bíblia — e está dentro da Bíblia. A fé que inclui dentro de si a voz que duvida dela é mais robusta do que a que a exclui. O sentido que sobrevive ao questionamento é o único que vale."),
    (145, 2, "MORTE_E_SENTIDO", "Os Vikings acreditavam em 'Ragnarok' — o fim inevitável dos próprios deuses. Mesmo Odin morreria. A grandeza não era escapar ao fim — era agir com dignidade sabendo que o fim era certo. O heroísmo norse é o heroísmo da finitude absoluta sem ilusão de excepção."),
    (145, 3, "MORTE_E_SENTIDO", "O biólogo Lynn Margulis argumentou que a morte de organismos individuais é o mecanismo pelo qual a evolução funciona — sem morte, sem variação geracional, sem adaptação. A mortalidade individual é o mecanismo do crescimento colectivo. A tua morte é tecnicamente necessária para que as gerações seguintes possam ser diferentes."),
    (145, 4, "MORTE_E_SENTIDO", "🧵 FIO: Eclesiastes, Ragnarok, Lynn Margulis. O que é que os três revelam sobre o papel que a mortalidade tem no sentido e no progresso?"),

    (146, 1, "MORTE_E_SENTIDO", "O arquitecto Louis Kahn perguntava a cada material o que queria ser. À tijolo perguntava: 'O que queres, tijolo?' E o tijolo respondia: 'Quero ser um arco.' A criatividade como escuta do que os materiais pedem. A vida como resposta ao que cada momento pede em vez de imposição do que planeias."),
    (146, 2, "MORTE_E_SENTIDO", "Os Hopi acreditam que os mortos se tornam 'kachinas' — espíritos que trazem chuva e fertilidade. Os mortos não desaparecem — transformam-se em agentes de fertilidade para os vivos. A morte não é ausência; é transformação em serviço. Uma cosmologia onde os mortos continuam a trabalhar para os vivos."),
    (146, 3, "MORTE_E_SENTIDO", "O médico e poeta americano William Carlos Williams: 'É difícil / arranjar a morte neste mundo / pois tão green / é a energia do poema.' A criatividade como argumento biológico contra a entropia. Criar é resistir ao apagamento — não negar a morte, mas responder-lhe com produção de ordem e beleza."),
    (146, 4, "MORTE_E_SENTIDO", "🧵 FIO: Louis Kahn, kachinas Hopi, Williams Carlos Williams. O que é que os três revelam sobre a criação como resposta à morte?"),

    (147, 1, "MORTE_E_SENTIDO", "A 'Selective Optimization with Compensation' de Paul Baltes: os idosos bem-sucedidos focam-se em menos domínios mas com maior profundidade, compensam capacidades perdidas com estratégias alternativas, e optimizam o que ainda funciona. É um modelo de envelhecimento como curadoria em vez de declínio. Aplicável a qualquer fase de vida com recursos limitados."),
    (147, 2, "MORTE_E_SENTIDO", "Jorge Luis Borges ficou cego aos 55 anos. Continuou a escrever através de ditados e a ler através de quem lhe lia. Disse que a cegueira foi um presente porque o forçou a trabalhar com o que estava dentro — a memória, a imaginação, a estrutura. A perda que concentra pode ser mais produtiva do que a abundância que dispersa."),
    (147, 3, "MORTE_E_SENTIDO", "A prática do Dzogchen — 'a grande perfeição' no budismo tibetano — ensina que a natureza fundamental da mente é luminosa e pura mas está coberta por pensamentos habituais. O trabalho não é construir algo — é remover o que cobre o que já está lá. O sentido não se constrói; descobre-se por subtracção."),
    (147, 4, "MORTE_E_SENTIDO", "🧵 FIO: Baltes, Borges cego, Dzogchen. O que é que os três revelam sobre o que a perda revela sobre o que importa?"),

    (148, 1, "MORTE_E_SENTIDO", "O legado é frequentemente citado como fonte de sentido — criar algo que persiste depois de ti. Mas os estudos de bem-estar no fim da vida mostram que o que as pessoas mais valorizam não é o legado mas as relações — quem amaram e quem as amou. O legado pode ser uma compensação para relações não suficientemente habitadas."),
    (148, 2, "MORTE_E_SENTIDO", "Sócrates disse: 'Nenhum mal pode acontecer a um homem bom, nem em vida nem na morte.' Não como ingenuidade — como conclusão de uma vida examinada. Se o teu bem não depende de circunstâncias externas, as circunstâncias externas não te podem destruir. A vulnerabilidade fundamental é proporcional à dependência de condições."),
    (148, 3, "MORTE_E_SENTIDO", "O 'good death' nas tradições indígenas da América do Norte envolvia não morrer sozinho, ser rodeado por família e comunidade, contar histórias da vida. A morte como narrativa e como testemunho colectivo. Morrer sem testemunhas é a versão moderna de ser esquecido antes do fim."),
    (148, 4, "MORTE_E_SENTIDO", "🧵 FIO: Legado vs relações, Sócrates, boa morte indígena. O que é que os três revelam sobre o que define uma vida com sentido?"),

    # =========================================================================
    # CATEGORIA 8: LINGUAGEM_E_PENSAMENTO — as palavras que te pensam (149-168)
    # =========================================================================

    (149, 1, "LINGUAGEM_E_PENSAMENTO", "Ludwig Wittgenstein começou com a ideia de que a linguagem pode mapear perfeitamente a realidade — e terminou a vida convencido de que a linguagem é um jogo social cujas regras mudam com o uso. O mesmo filósofo refutou a sua própria teoria central. A disposição para refutar o próprio trabalho é o critério de honestidade intelectual."),
    (149, 2, "LINGUAGEM_E_PENSAMENTO", "Os Pirahã da Amazónia não têm números acima de dois, sem conceito de cor, sem história de gerações passadas. O linguista Daniel Everett, que foi missionário e perdeu a fé ao estudá-los, concluiu que os limites da linguagem são os limites do pensamento disponível. Mas também: que se pode ter vida rica com muito menos linguagem do que julgamos necessário."),
    (149, 3, "LINGUAGEM_E_PENSAMENTO", "Confúcio quando perguntado qual seria a sua primeira acção se governasse um estado, respondeu: 'Rectificar os nomes.' A linguagem corrupta — palavras que não correspondem à realidade — produz pensamento corrupto e depois acção corrupta. O cuidado com as palavras é o começo da ética."),
    (149, 4, "LINGUAGEM_E_PENSAMENTO", "🧵 FIO: Wittgenstein, Pirahã, Confúcio. O que é que os três revelam sobre a relação entre as palavras que usas e o mundo que consegues pensar?"),

    (150, 1, "LINGUAGEM_E_PENSAMENTO", "O 'Newspeak' de George Orwell em 1984 não era sobre substituir palavras — era sobre reduzir o vocabulário até que certas ideias se tornassem literalmente impensáveis. A liberdade linguística e a liberdade política são o mesmo fenómeno. Controlar o vocabulário é controlar o espaço de pensamento disponível."),
    (150, 2, "LINGUAGEM_E_PENSAMENTO", "Os Inuit têm muitas palavras para neve — não porque sejam especialmente poéticos, mas porque a distinção entre tipos de neve é questão de sobrevivência. O vocabulário especializado que uma comunidade desenvolve revela o que nessa comunidade tem consecuências reais. As tuas palavras mais precisas indicam onde a tua vida tem textura."),
    (150, 3, "LINGUAGEM_E_PENSAMENTO", "O filósofo Paul Ricoeur passava a vida a traduzir — literalmente entre línguas e metaforicamente entre culturas, épocas e tradições. Dizia que a tradução revelava que as línguas não eram sistemas paralelos mas perspectivas diferentes sobre o real. O que não tem tradução em português que usas regularmente?"),
    (150, 4, "LINGUAGEM_E_PENSAMENTO", "🧵 FIO: Newspeak, Inuit e neve, Ricoeur. O que é que os três revelam sobre o que o teu vocabulário actual te impede de pensar?"),

    (151, 1, "LINGUAGEM_E_PENSAMENTO", "O 'framing effect': a mesma informação apresentada como '90% de sobrevivência' vs '10% de mortalidade' produz decisões consistentemente diferentes. Não é irracionalidade — é processamento linguístico. A forma das palavras não descreve neutras a realidade; activa respostas emocionais que determinam a escolha."),
    (151, 2, "LINGUAGEM_E_PENSAMENTO", "Os Japoneses têm 'amae' — a dependência agradável e expectativa de benevolência de alguém próximo. Existe em português? Parcialmente, mas sem a precisão. Conceitos sem palavra na tua língua são experiências que tens mas que não consegues articular — o que significa que não consegues examinar, comparar, ou comunicar."),
    (151, 3, "LINGUAGEM_E_PENSAMENTO", "O poeta Rainer Maria Rilke: 'Se a tua vida quotidiana parece pobre, não a culpes a ela; culpa-te a ti próprio por não seres suficientemente poeta para evocar as suas riquezas.' A pobreza experiencial é pobreza linguística. Quem tem mais palavras para descrever o que sente, sente mais — ou pelo menos acede ao que sente com mais precisão."),
    (151, 4, "LINGUAGEM_E_PENSAMENTO", "🧵 FIO: Framing effect, amae japonês, Rilke. O que é que os três revelam sobre a relação entre vocabulário e experiência?"),

    (152, 1, "LINGUAGEM_E_PENSAMENTO", "A linguagem é aproximadamente 50% do que comunicamos — o resto é tom, ritmo, pausa, postura. Mas quando lemos, perdemos os 50% não-verbais. Uma piada, uma ironia, uma afirmação profunda — tudo fica dependente dos 50% que o texto suprime. Ler é co-criar com o que falta."),
    (152, 2, "LINGUAGEM_E_PENSAMENTO", "O filósofo Walter Benjamin argumentou que a tradução revela a 'língua pura' que existe potencialmente por baixo de todas as línguas — o que todas as línguas tentam dizer e nenhuma diz completamente. O original e a tradução são fragmentos complementares de algo que nunca foi dito perfeitamente. A comunicação como aproximação assimptótica."),
    (152, 3, "LINGUAGEM_E_PENSAMENTO", "Os estudos de bilinguismo mostram que pessoas que pensam num segundo idioma tomam decisões mais racionais sobre dilemas éticos do que quando pensam na língua materna. A língua materna activa respostas emocionais mais fortes; o segundo idioma cria distância que permite mais análise. A linguagem que usas muda literalmente quem decides ser."),
    (152, 4, "LINGUAGEM_E_PENSAMENTO", "🧵 FIO: Comunicação não-verbal, Benjamin, bilinguismo ético. O que é que os três revelam sobre como a língua que usas molda as decisões que tomas?"),

    (153, 1, "LINGUAGEM_E_PENSAMENTO", "O 'linguistic relativity' — hipótese Sapir-Whorf — na sua versão forte foi refutada; na versão fraca sobrevive: a linguagem influencia o pensamento sem o determinar completamente. Os falantes de russo, que têm palavras separadas para azul claro e escuro, distinguem as cores mais rapidamente que falantes de inglês. A língua acelera ou atrasa o pensamento."),
    (153, 2, "LINGUAGEM_E_PENSAMENTO", "Sócrates não escreveu nada — deliberadamente. Acreditava que o pensamento escrito era morto comparado com o diálogo vivo, que não conseguia responder a perguntas nem adaptar-se ao interlocutor. Toda a filosofia que conhecemos como 'socrática' foi escrita por outros sobre Sócrates. O pensador mais influente da filosofia ocidental era anti-escrita."),
    (153, 3, "LINGUAGEM_E_PENSAMENTO", "O poeta Pablo Neruda dizia que aprendia português ouvindo-o falar por pessoas que o amavam. A língua absorvida emocionalmente penetra de forma diferente da língua estudada analiticamente. Há um conhecimento de uma língua que é corporal antes de ser cerebral."),
    (153, 4, "LINGUAGEM_E_PENSAMENTO", "🧵 FIO: Whorf fraco, Sócrates anti-escrita, Neruda. O que é que os três revelam sobre as diferentes formas de saber uma língua?"),

    (154, 1, "LINGUAGEM_E_PENSAMENTO", "O 'metalanguage' — linguagem sobre linguagem — é uma capacidade aparentemente única nos humanos. Podemos falar sobre o facto de estarmos a falar, pensar sobre o acto de pensar. Esta recursividade é, para Noam Chomsky, o núcleo do que torna a linguagem humana única. A consciência é linguagem que se dobra sobre si própria."),
    (154, 2, "LINGUAGEM_E_PENSAMENTO", "O 'jargão' especializado de qualquer área — jurídico, médico, filosófico — não é obscurantismo; é precisão. Cada termo técnico substitui um parágrafo de explicação. Aprender a linguagem de uma área é ganhar acesso a um modo de pensamento. Ignorar o jargão por ser 'pretensioso' é recusar ferramentas de precisão."),
    (154, 3, "LINGUAGEM_E_PENSAMENTO", "Joan Didion: 'Escrevo para perceber o que penso.' Não escreve pensamentos que já tem — usa a escrita para descobrir o que pensa. A escrita como instrumento de pensamento, não de comunicação. O que escreves regularmente sem intenção de mostrar é a tua prática de pensamento mais honesta."),
    (154, 4, "LINGUAGEM_E_PENSAMENTO", "🧵 FIO: Metalanguage, jargão, Joan Didion. O que é que os três revelam sobre a escrita como tecnologia de pensamento?"),

    (155, 1, "LINGUAGEM_E_PENSAMENTO", "O linguista George Lakoff mapeou as metáforas conceptuais do inglês e descobriu que estruturam o pensamento sem que nos apercebamos. 'Argument is war' — atacar posições, defender argumentos, ganhar debates. Se a metáfora fosse 'argument is a dance', o que mudaria nas nossas discussões? A metáfora que usas para uma actividade determina o que fazes nessa actividade."),
    (155, 2, "LINGUAGEM_E_PENSAMENTO", "Os japoneses têm 'kuuki wo yomu' — 'ler o ar' — a capacidade de perceber o que não é dito numa situação social e agir em conformidade. É considerada uma competência essencial de inteligência interpessoal. Culturas diferentes têm inteligências diferentes que não têm equivalente linguístico nas outras — e portanto não são ensinadas."),
    (155, 3, "LINGUAGEM_E_PENSAMENTO", "Wittgenstein: 'Os limites da minha linguagem são os limites do meu mundo.' Não porque o mundo não exista além da linguagem — mas porque sem linguagem não consegues habitar as partes do mundo que ela não alcança. Cada língua que aprendes não acrescenta vocabulário; abre novos territórios da realidade."),
    (155, 4, "LINGUAGEM_E_PENSAMENTO", "🧵 FIO: Metáforas de Lakoff, kuuki wo yomu, Wittgenstein. O que é que os três revelam sobre o que está além dos limites da tua linguagem actual?"),

    (156, 1, "LINGUAGEM_E_PENSAMENTO", "O 'doublespeak' — linguagem deliberadamente vaga ou eufemística para esconder realidades desagradáveis — é o uso inverso da linguagem: em vez de clarificar, obscurece. 'Collateral damage', 'enhanced interrogation', 'restructuring'. Quando notas que uma palavra te incomoda menos do que o que descreve, está a acontecer doublespeak."),
    (156, 2, "LINGUAGEM_E_PENSAMENTO", "Os gregos antigos tinham 'logos' — razão/palavra/discurso — como o princípio fundamental do cosmos. Para Heráclito, logos era o que governava tudo, o padrão universal. Para o Evangelho de João, 'no princípio era o Verbo' — logos — e logos era Deus. Dois mundos radicalmente distintos partilhavam a crença de que a realidade era, no fundo, linguística."),
    (156, 3, "LINGUAGEM_E_PENSAMENTO", "O 'positive self-talk' tem suporte empírico — falar contigo próprio na segunda pessoa ('tu consegues') é mais eficaz do que na primeira ('eu consigo'). A distância gramatical do self cria perspectiva. A linguagem que usas internamente não é neutra; é arquitectura da tua psicologia."),
    (156, 4, "LINGUAGEM_E_PENSAMENTO", "🧵 FIO: Doublespeak, logos grego/cristão, positive self-talk. O que é que os três revelam sobre o poder das palavras sobre a realidade que habitas?"),

    (157, 1, "LINGUAGEM_E_PENSAMENTO", "O filósofo Jacques Derrida argumentou que toda a linguagem é diferida — cada palavra aponta para outras palavras que apontam para outras palavras sem nunca chegar a um significado fixo. O sentido é sempre provisional e contextual. Não como relativismo — como reconhecimento de que a linguagem é sempre aberta e viva, nunca fechada."),
    (157, 2, "LINGUAGEM_E_PENSAMENTO", "Os Mandarin falantes que aprendem inglês reportam consistentemente que se sentem 'pessoas diferentes' nas duas línguas — mais directos e assertivos em inglês, mais contextuais e relacionais em mandarim. Não performance — diferença genuínas de self. A personalidade tem uma dimensão linguística."),
    (157, 3, "LINGUAGEM_E_PENSAMENTO", "O escritor James Baldwin: 'Não é a língua do opressor que nos prende — é o nosso silêncio.' A recusa de nomear o que experiencias — o sofrimento, a injustiça, o desejo — entrega o poder de nomeação a quem quer que o nomeie em teu lugar. A linguagem como instrumento de libertação começa pela recusa do silêncio."),
    (157, 4, "LINGUAGEM_E_PENSAMENTO", "🧵 FIO: Derrida, self bilíngue, Baldwin. O que é que os três revelam sobre o poder de nomear a tua própria experiência?"),

    (158, 1, "LINGUAGEM_E_PENSAMENTO", "A 'catharsis' de Aristóteles — a purificação emocional que a tragédia produz — funciona linguisticamente: ver representado o sofrimento que não consegues articular dá-lhe nome e forma. O teatro como terapia linguística. Obras que te fazem chorar raramente são sobre o que a história descreve — são sobre algo teu que a história nomeia."),
    (158, 2, "LINGUAGEM_E_PENSAMENTO", "O linguista Roman Jakobson identificou seis funções da linguagem: referencial, emotiva, conativa, fática, metalinguística, poética. A maioria das conversas usa principalmente a 'fática' — manter a ligação social, não transmitir informação. 'Como estás?' não é uma pergunta; é um ritual de presença. Saber que função estás a usar em cada momento é inteligência comunicativa."),
    (158, 3, "LINGUAGEM_E_PENSAMENTO", "Os investigadores de 'narrative medicine' mostram que pedir a doentes que escrevam sobre a sua doença melhora outcomes clínicos mensuráveis — não só o bem-estar subjectivo. Dar linguagem ao sofrimento não é apenas psicológico — é fisiológico. O corpo responde à nomeação."),
    (158, 4, "LINGUAGEM_E_PENSAMENTO", "🧵 FIO: Catharsis, Jakobson, narrative medicine. O que é que os três revelam sobre o poder terapêutico de nomear o que sentes?"),

    (159, 1, "LINGUAGEM_E_PENSAMENTO", "Noam Chomsky propôs que os humanos têm uma 'gramática universal' inata — uma estrutura linguística pré-instalada que permite aprender qualquer língua. Se for verdade, a capacidade linguística não é aprendida do zero; é activada pelo input. A linguagem que usas activa estruturas que já estavam lá — não as cria."),
    (159, 2, "LINGUAGEM_E_PENSAMENTO", "O 'code-switching' — a mudança automática entre registos linguísticos consoante o contexto — é mais do que adaptação. Os estudos mostram que os code-switchers activam diferentes redes neurais em diferentes contextos. Quando mudas de linguagem, mudas de modo de processamento. A fluidez de contexto é fluidez cognitiva."),
    (159, 3, "LINGUAGEM_E_PENSAMENTO", "Maria Montessori observou que crianças aprendem a falar sem instrução explícita — e que o mesmo período sensível que permite a aquisição de linguagem permite também a aquisição de leitura, matemática e música, se o ambiente o oferecer. O que o ambiente não oferece no momento sensível é radicalmente mais difícil de adquirir depois."),
    (159, 4, "LINGUAGEM_E_PENSAMENTO", "🧵 FIO: Chomsky, code-switching, Montessori. O que é que os três revelam sobre a linguagem como capacidade inata vs adquirida?"),

    (160, 1, "LINGUAGEM_E_PENSAMENTO", "O 'whispering' — conversa em voz baixa — activa uma resposta de intimidade no cérebro do ouvinte independentemente do conteúdo. O ASMR explora este mecanismo deliberadamente. O modo como dizes algo modifica o que é dito de formas que transcendem a semântica. A linguagem corporal é linguagem."),
    (160, 2, "LINGUAGEM_E_PENSAMENTO", "Isaiah Berlin distinguiu dois conceitos de liberdade: 'negativa' — ausência de obstáculos — e 'positiva' — capacidade real de agir. São duas liberdades completamente distintas que o mesmo vocabulário comprime. A falta de linguagem precisa para a diferença produziu séculos de debates políticos onde os interlocutores não percebiam que falavam de coisas diferentes."),
    (160, 3, "LINGUAGEM_E_PENSAMENTO", "A escritora Clarice Lispector dizia que a língua portuguesa era 'a minha pátria'. Chegou ao Brasil com 2 anos, falante nativa de iídiche e russo. A língua adoptada tornou-se a língua da intimidade — o que sugere que a língua materna não é necessariamente a da mãe, mas a da expressão mais profunda de si próprio."),
    (160, 4, "LINGUAGEM_E_PENSAMENTO", "🧵 FIO: ASMR/whisper, Berlin, Lispector. O que é que os três revelam sobre a diferença entre o que dizes e o que comunicas?"),

    (161, 1, "LINGUAGEM_E_PENSAMENTO", "O 'untranslatable' — palavras sem equivalente noutras línguas — são mapas do que uma cultura considera suficientemente importante para precisar de nome preciso. 'Saudade', 'schadenfreude', 'mamihlapinatapai', 'ya'aburnee'. Cada palavra sem tradução é uma experiência humana que a tua língua ainda não consegue agarrar com precisão."),
    (161, 2, "LINGUAGEM_E_PENSAMENTO", "Os estudos de 'verbal overshadowing' mostram que tentar descrever verbalmente um rosto depois de o veres impede o reconhecimento posterior. A linguagem pode sobrescrever a memória perceptual. Nalgumas situações, as palavras que usas para descrever a experiência destroem a experiência. Há domínios onde a linguagem é o inimigo do conhecimento."),
    (161, 3, "LINGUAGEM_E_PENSAMENTO", "Martin Luther King não disse 'eu tenho um plano.' Disse 'eu tenho um sonho.' A diferença linguística não é retórica — é ontológica. Um plano é operacional; um sonho é imagético e afectivo. O que atinge milhões não é argumentação — é imagem linguística que activa emoção e imaginação simultaneamente."),
    (161, 4, "LINGUAGEM_E_PENSAMENTO", "🧵 FIO: Intraduzíveis, verbal overshadowing, MLK. O que é que os três revelam sobre os limites e o poder das palavras que escolhes?"),

    (162, 1, "LINGUAGEM_E_PENSAMENTO", "O 'expressive writing' de James Pennebaker: escrever sobre experiências emocionalmente difíceis durante 15 minutos por dia durante 4 dias melhora a saúde física mensurável — menos visitas ao médico, melhor função imune. Não porque 'libera'; porque cria coerência narrativa onde havia caos. O cérebro que tem história sobre o que experienciou fica menos stressado do que o que tem fragmentos."),
    (162, 2, "LINGUAGEM_E_PENSAMENTO", "O 'apophatic theology' — a teologia negativa — diz que Deus só pode ser descrito pelo que não é: não finito, não temporal, não causado. A lista do que Deus não é é infinita; a lista do que é, impossível. Aplicado ao auto-conhecimento: às vezes saber precisamente o que não és é mais honesto e mais útil do que tentar definir o que és."),
    (162, 3, "LINGUAGEM_E_PENSAMENTO", "Os estudos de semântica mostram que as crianças adquirem palavras para objectos concretos antes de palavras para conceitos abstractos — e que conceitos abstractos são quase sempre derivados metaforicamente de conceitos concretos. 'Compreender' vem de 'agarrar'. 'Deprimido' de 'pressionado para baixo'. O abstracto é sempre, no fundo, corporal."),
    (162, 4, "LINGUAGEM_E_PENSAMENTO", "🧵 FIO: Pennebaker, teologia negativa, abstracto como corporal. O que é que os três revelam sobre o que acontece quando dás forma linguística ao que sentes?"),

    (163, 1, "LINGUAGEM_E_PENSAMENTO", "O 'argot' — gíria de grupo — não é só comunicação; é marcador de identidade e fronteira. Os grupos criam linguagem própria para reconhecer membros e excluir outsiders. A linguagem que usas com os teus amigos mais próximos é um mapa da tua tribo — e uma barreira para quem não pertence."),
    (163, 2, "LINGUAGEM_E_PENSAMENTO", "O filósofo Emmanuel Levinas argumentou que o rosto do outro — a sua vulnerabilidade nua — nos endereça uma exigência ética que a linguagem não consegue capturar completamente. A ética precede a linguagem. Há uma comunicação pré-verbal que acontece no encontro físico que a conversa escrita jamais substitui."),
    (163, 3, "LINGUAGEM_E_PENSAMENTO", "O poeta Herberto Helder: 'A poesia não diz — mostra.' A distinção linguística entre dizer e mostrar é filosófica, não estética. 'A neve é branca' diz; uma foto de neve mostra. A poesia e a arte mostram o que a linguagem proposicional não consegue dizer — não porque sejam menos precisas, mas porque são precisas de forma diferente."),
    (163, 4, "LINGUAGEM_E_PENSAMENTO", "🧵 FIO: Argot, Levinas, Herberto Helder. O que é que os três revelam sobre o que acontece na comunicação que está além das palavras?"),

    (164, 1, "LINGUAGEM_E_PENSAMENTO", "O 'language of laughter' — riso — é universal e pré-linguístico. Bebés riem antes de falar. Primatas riem. O riso é comunicação social que a linguagem não consegue substituir — só acompanhar. Quando a seriedade excessiva elimina o riso de um contexto, elimina também uma dimensão inteira de ligação social que as palavras não conseguem criar."),
    (164, 2, "LINGUAGEM_E_PENSAMENTO", "Os estudos de 'linguistic agency' mostram que linguagem passiva — 'o copo partiu-se' vs 'eu parti o copo' — activa menos memória do evento e menos sentido de responsabilidade. Culturas com mais uso da passiva têm menos cultura de responsabilização. A gramática modela a ética."),
    (164, 3, "LINGUAGEM_E_PENSAMENTO", "Samuel Beckett escolheu escrever em francês apesar de ser irlandês de língua inglesa — porque o francês, que não era a sua língua materna, o obrigava a mais precisão e menos eloquência. A dificuldade da língua estrangeira como filtro da palavra fácil e desnecessária. O obstáculo linguístico como instrumento de claridade."),
    (164, 4, "LINGUAGEM_E_PENSAMENTO", "🧵 FIO: Riso pré-linguístico, linguagem passiva, Beckett. O que é que os três revelam sobre o que a linguagem pode e não pode fazer?"),

    (165, 1, "LINGUAGEM_E_PENSAMENTO", "O 'silence as language' — o silêncio como forma de comunicação — varia radicalmente entre culturas. No Japão, o silêncio numa negociação sinaliza reflexão profunda; no contexto ocidental, pressão para preencher o espaço. Quem controla o silêncio controla a conversa de forma mais poderosa do que quem fala mais."),
    (165, 2, "LINGUAGEM_E_PENSAMENTO", "O linguista Michael Halliday identificou que as crianças usam a linguagem para sete funções distintas antes dos 3 anos: instrumental, regulatória, interaccional, pessoal, heurística, imaginativa, informativa. A última — informativa — é tipicamente a última a emergir. As crianças usam a linguagem para fazer coisas muito antes de a usarem para descrever coisas."),
    (165, 3, "LINGUAGEM_E_PENSAMENTO", "O filósofo Paul Austin cunhou a 'speech act theory': quando dizes 'prometo', 'condeno', 'baptizo', 'absolvo', não estás a descrever algo que aconteceu — estás a fazer acontecer algo. Palavras que criam realidade ao serem ditas. Que palavras na tua vida têm esse poder constitutivo?"),
    (165, 4, "LINGUAGEM_E_PENSAMENTO", "🧵 FIO: Silêncio cultural, Halliday, speech acts. O que é que os três revelam sobre as formas de linguagem que usas sem reconhecer como linguagem?"),

    (166, 1, "LINGUAGEM_E_PENSAMENTO", "O 'dysphemism treadmill' — a tendência das palavras que substituem termos negativos de adquirirem as mesmas conotações: 'retardado' substituiu 'idiota' que substituiu 'imbecil' — todos termos médicos que se tornaram insultos. O problema não é a palavra; é o pensamento que a usa. Mudar palavras sem mudar pensamentos é cosmética linguística."),
    (166, 2, "LINGUAGEM_E_PENSAMENTO", "O físico Richard Feynman dizia que sabia quando não percebia realmente algo: quando não conseguia explicá-lo a uma criança de 8 anos. A clareza linguística como teste de compreensão real. O jargão que não consegues simplificar não é precisão — é opacidade."),
    (166, 3, "LINGUAGEM_E_PENSAMENTO", "Os Gregos tinham 'agora' — o espaço público de debate, o lugar onde as palavras tinham consequências políticas. A democracia não foi apenas uma ideia política — foi uma tecnologia de linguagem que tornava a palavra pública consequente. A perda do espaço público de debate é a perda da linguagem como prática política."),
    (166, 4, "LINGUAGEM_E_PENSAMENTO", "🧵 FIO: Dysphemism treadmill, Feynman, ágora grega. O que é que os três revelam sobre a diferença entre linguagem que esclarece e linguagem que obscurece?"),

    (167, 1, "LINGUAGEM_E_PENSAMENTO", "O escritor Jorge Amado dizia que aprendia o que escrevia enquanto o escrevia — que o conhecimento emergia no acto da escrita, não antes. A escrita não é transcrição do pensamento; é o próprio pensamento em acção. O que escreves sem saber o que vais escrever contém o teu pensamento mais original."),
    (167, 2, "LINGUAGEM_E_PENSAMENTO", "Os investigadores de 'linguistic complexity' mostram que líderes sob stress usam linguagem mais simples e mais absolutista. A complexidade linguística é um indicador de complexidade cognitiva — e ambas deterioram sob pressão. A linguagem como barómetro do estado mental."),
    (167, 3, "LINGUAGEM_E_PENSAMENTO", "O filósofo Hans-Georg Gadamer argumentou que o horizonte do compreendido se alarga inevitavelmente quando dois horizontes diferentes se encontram — a 'fusão de horizontes'. Cada conversa genuína muda ambos os interlocutores. Uma conversa onde ninguém muda de perspectiva não é conversa — é monólogos paralelos."),
    (167, 4, "LINGUAGEM_E_PENSAMENTO", "🧵 FIO: Jorge Amado, complexidade linguística, Gadamer. O que é que os três revelam sobre o que uma conversa genuína faz ao teu pensamento?"),

    (168, 1, "LINGUAGEM_E_PENSAMENTO", "O 'logotherapy' de Viktor Frankl usa a linguagem — especificamente o diálogo socrático e a 'intenção paradoxal' — para reorganizar o significado que o paciente atribui à sua situação. Não muda os factos; muda a linguagem com que os factos são habitados. A terapia mais eficaz pode ser simplesmente encontrar palavras mais verdadeiras para o que experiencias."),
    (168, 2, "LINGUAGEM_E_PENSAMENTO", "Os Xhosa da África do Sul têm 'ubuntu ngumuntu ngabantu' — 'a pessoa é pessoa através de outras pessoas.' A identidade é gramaticalmente impossível no singular. O self é, na sua estrutura linguística mais básica, plural e relacional. A solidão não é ausência de outros; é ausência de linguagem partilhada que te constitui como pessoa."),
    (168, 3, "LINGUAGEM_E_PENSAMENTO", "Samuel Johnson disse: 'O idioma de um povo é o espelho da sua mente.' Não o vocabulário — a estrutura: o que pode ser dito, o que deve ser calado, o que se diz com ironia porque não pode ser dito directamente. A linguagem que herdaste é o mapa do pensamento que a tua cultura considera possível. E o mapa não é o território."),
    (168, 4, "LINGUAGEM_E_PENSAMENTO", "🧵 FIO: Logotherapy, ubuntu Xhosa, Samuel Johnson. O que é que os três revelam sobre a linguagem como fundação do self?"),
    (169, 1, "PODER_INVISIVEL", "O 'agenda-setting' nos media: os jornais não dizem o que pensar — dizem em que pensar. A escolha do que cobre e do que ignora é mais poderosa do que qualquer editorial. O espaço de atenção pública é finito; quem controla o que entra nesse espaço controla o debate sem escrever uma única opinião."),
    (169, 2, "PODER_INVISIVEL", "Os astecas tinham um sistema tributário sofisticado em que as cidades conquistadas pagavam em trabalho, não em ouro. O Império Asteca era em grande parte administrado pelas próprias populações subjugadas. O poder mais eficiente não governa directamente — cria estruturas em que os governados se governam a si próprios."),
    (169, 3, "PODER_INVISIVEL", "O 'softpower' de Joseph Nye — a capacidade de atrair em vez de coagir. Os Estados Unidos exportaram cultura, língua, estilo de vida durante décadas com mais eficácia do que qualquer exército. Quando alguém usa jeans, ouve hip-hop e quer estudar em Boston sem saber porquê, o softpower já foi exercido."),
    (169, 4, "PODER_INVISIVEL", "🧵 FIO: Agenda-setting, tributação asteca, softpower. O que é que os três revelam sobre o poder que funciona sem que te apercebas de que é exercido?"),

    (170, 1, "PODER_INVISIVEL", "O 'gatekeeping' nas indústrias criativas: antes da internet, editores, produtores e galeristas decidiam o que o mundo via e ouvia. A democratização criativa não eliminou os gatekeepers — deslocou-os para os algoritmos. O portão mudou de mãos; a estrutura de portão manteve-se."),
    (170, 2, "PODER_INVISIVEL", "Nos sistemas feudais medievais, o senhor feudal não precisava de vigiar os servos — a estrutura económica tornava a fuga praticamente impossível. O poder mais estável não depende de vigilância activa; cria condições em que a resistência é materialmente irracional."),
    (170, 3, "PODER_INVISIVEL", "O 'nudge' de Thaler e Sunstein: a arquitectura de escolha — a ordem em que as opções aparecem, a que está pré-seleccionada, o que exige esforço e o que é automático — determina as decisões de milhões sem coerção. O estado pode guiar comportamentos sem leis. A liberdade de escolha é compatível com a manipulação de escolhas."),
    (170, 4, "PODER_INVISIVEL", "🧵 FIO: Gatekeeping, feudalismo, nudge. O que é que os três revelam sobre as estruturas invisíveis que determinam as tuas opções antes de escolheres?"),

    (171, 1, "PODER_INVISIVEL", "A 'hegemonia cultural' de Gramsci: a classe dominante não mantém o poder apenas pela força — mantém-no convencendo os dominados de que a ordem existente é natural, inevitável e justa. A revolução mais difícil não é política; é epistemológica — é perceber que o que parece senso comum é ideologia sedimentada."),
    (171, 2, "PODER_INVISIVEL", "Os Romanos absorviam os deuses dos povos conquistados no seu próprio panteão. Não era tolerância — era estratégia de cooptação cultural. Quando os teus deuses estão dentro do sistema do conquistador, a resistência cultural torna-se teologicamente complicada. O poder que inclui é mais difícil de rejeitar do que o que exclui."),
    (171, 3, "PODER_INVISIVEL", "O 'credentialism' — a exigência de certificados formais para acesso a posições — não mede competência; mede conformidade com o sistema de formação. Quem não pode pagar ou não tem acesso ao sistema de credenciação fica excluído independentemente do talento real. A meritocracia é frequentemente credencialismo disfarçado."),
    (171, 4, "PODER_INVISIVEL", "🧵 FIO: Gramsci, deuses romanos, credencialismo. O que é que os três revelam sobre o poder que se mantém sendo aceite como natural?"),

    (172, 1, "PODER_INVISIVEL", "O 'panopticon' de Bentham — a prisão circular onde cada prisioneiro pode ser observado a qualquer momento sem saber quando está a ser observado — foi o modelo de Foucault para a modernidade. A vigilância efectiva não precisa de ser constante; precisa de ser possível. A ameaça da observação é suficiente para produzir auto-regulação."),
    (172, 2, "PODER_INVISIVEL", "Os Medici em Florença financiavam arte, filosofia e ciência — e usavam a rede de artistas e pensadores que criaram como capital social e diplomático. O mecenato não era filantropia; era construção de reputação e influência que abria portas que o ouro sozinho não abria."),
    (172, 3, "PODER_INVISIVEL", "A 'overton window' — a janela das ideias politicamente aceitáveis — pode ser deliberadamente movida por actores que avançam posições extremas que tornam as moderadas parecer razoáveis. O extremismo deliberado como ferramenta de moderação do debate."),
    (172, 4, "PODER_INVISIVEL", "🧵 FIO: Panopticon, Medici, Overton Window. O que é que os três revelam sobre o poder que opera através da vigilância, da cultura e da linguagem?"),

    (173, 1, "PODER_INVISIVEL", "Os estudos de negociação mostram consistentemente que quem faz a primeira oferta âncora o resultado — mesmo quando a âncora é absurda. O poder de definir o ponto de partida é maior do que o poder de argumentar a partir daí. Em qualquer negociação, a pessoa que enquadra os termos ganhou antes de começar."),
    (173, 2, "PODER_INVISIVEL", "O 'tribunal da opinião pública' funciona sem juízes, sem leis, sem devido processo. Uma pessoa pode ser destruída profissionalmente por acusação sem prova, julgada por pessoas sem informação completa, sem direito a defesa adequada. O poder da reputação social é inversamente proporcional ao controlo que tens sobre ela."),
    (173, 3, "PODER_INVISIVEL", "Hannah Arendt distinguiu 'poder' de 'violência': o poder é colectivo e requer consentimento; a violência é individual e destrói o poder quando o substitui. Um regime que governa apenas pela violência já perdeu o poder real — governa por medo, não por autoridade. A violência é o sintoma da impotência política."),
    (173, 4, "PODER_INVISIVEL", "🧵 FIO: Âncora de negociação, tribunal da opinião, Arendt. O que é que os três revelam sobre as formas de poder que não precisam de força física?"),

    (174, 1, "PODER_INVISIVEL", "O 'information asymmetry' — quando uma parte numa transacção tem mais informação que a outra — é a base de quase todo o poder económico moderno. George Akerlof ganhou o Nobel por mostrar que mercados com informação assimétrica falham sistematicamente. Quem controla a informação controla o preço."),
    (174, 2, "PODER_INVISIVEL", "Os Jesuítas do século XVI criaram as primeiras redes de intelligence globais — correspondência sistemática entre as suas missões em todo o mundo que produzia um mapa de informação sobre comércio, política e cultura que nenhum estado tinha. O poder do conhecimento agregado precede o poder militar."),
    (174, 3, "PODER_INVISIVEL", "O 'regulatory capture' — quando as agências reguladoras de uma indústria passam a ser controladas pela indústria que deveriam regular. Aconteceu com a banca, a farmacêutica, a energia. O mecanismo de protecção torna-se o mecanismo de cumplicidade. O poder suficientemente concentrado coloniza os seus próprios controlos."),
    (174, 4, "PODER_INVISIVEL", "🧵 FIO: Informação assimétrica, Jesuítas, regulatory capture. O que é que os três revelam sobre como o poder se mantém controlando o que sabes?"),

    (175, 1, "PODER_INVISIVEL", "O 'halo effect' — a tendência para atribuir qualidades positivas a pessoas fisicamente atraentes, alto, com voz grave. Os estudos mostram que CEOs de empresas do S&P 500 têm em média 6 centímetros a mais do que a média americana. O poder não é distribuído de acordo com a competência; é distribuído de acordo com sinais de competência."),
    (175, 2, "PODER_INVISIVEL", "Os Habsburgo mantiveram o maior império europeu durante séculos não através de conquista militar mas através de casamentos estratégicos. O poder dinástico era literalmente biológico — construído em genealogia, não em exércitos. A aliança matrimonial como instrumento geopolítico."),
    (175, 3, "PODER_INVISIVEL", "O 'revolving door' entre governo e indústria — a migração de reguladores para o sector privado que regulavam e vice-versa — cria uma classe de poder fluida que opera igualmente dentro e fora do estado. O poder real não é o cargo; é a rede de relações que o cargo constrói."),
    (175, 4, "PODER_INVISIVEL", "🧵 FIO: Halo effect, Habsburgo, revolving door. O que é que os três revelam sobre como o poder se legitima através de sinais em vez de substância?"),

    (176, 1, "PODER_INVISIVEL", "O 'knowledge economy' transformou informação em capital — mas de forma assimétrica. As empresas que detêm dados pessoais de milhões têm poder sem precedente histórico: sabem o que desejas antes de o saber tu, e podem vender esse conhecimento a quem quer influenciar as tuas decisões."),
    (176, 2, "PODER_INVISIVEL", "Os monarcas medievais usavam a confissão religiosa como instrumento de controlo político. O padre ouvia os segredos mais íntimos da população e reportava ao poder eclesiástico. O sacramento como tecnologia de vigilância. A intimidade como vulnerabilidade colectiva gerida pelo poder."),
    (176, 3, "PODER_INVISIVEL", "O 'financialização' da economia — a transformação de tudo em activo financeiro, incluindo dívida — criou uma classe de poder que não produz nada mas extrai valor de tudo. O rentier não trabalha; possui instrumentos que trabalham por ele. O poder do século XXI é capital que gera capital sem trabalho."),
    (176, 4, "PODER_INVISIVEL", "🧵 FIO: Data economy, confissão medieval, financialização. O que é que os três revelam sobre como o poder moderno extrai valor da tua intimidade e do teu tempo?"),

    (177, 1, "PODER_INVISIVEL", "A 'Asch conformity' no contexto do poder: quando a autoridade está presente, a taxa de conformidade com respostas erradas sobe para 80%. A maioria das pessoas não precisa de ser coagida a conformar-se — precisa apenas de ver que outros conformam e que a autoridade observa. O poder opera através da antecipação, não da punição."),
    (177, 2, "PODER_INVISIVEL", "Os eunucos na corte chinesa eram deliberadamente escolhidos para posições de poder porque, sem descendentes, não podiam criar dinastias alternativas. O poder que recruta pessoas sem bases de poder próprio é mais estável do que o que recruta por competência. A fragilidade como qualificação."),
    (177, 3, "PODER_INVISIVEL", "O 'sycophancy trap' nas organizações hierárquicas: quem está no topo recebe progressivamente menos informação verdadeira porque os subordinados filtram o que pensam que o líder quer ouvir. Quanto mais poder tens, mais isolado ficas da realidade. O poder corrói o acesso ao que o poder precisa para funcionar."),
    (177, 4, "PODER_INVISIVEL", "🧵 FIO: Asch e autoridade, eunucos da corte, sycophancy trap. O que é que os três revelam sobre os mecanismos que mantêm o poder sem coerção activa?"),

    (178, 1, "PODER_INVISIVEL", "O 'Broken Windows Policing' — policiamento intensivo de pequenos crimes para prevenir grandes — foi aplicado em Nova Iorque nos anos 90 com resultados visíveis mas à custa de encarceramento massivo de minorias. A política de ordem é sempre uma política de quem define a desordem."),
    (178, 2, "PODER_INVISIVEL", "Os primeiros sindicatos foram declarados ilegais como 'conspiração em restrição do comércio'. A legalidade de uma forma de poder colectivo é definida pelo poder existente. O que hoje é direito laboral básico foi crime durante décadas. A legitimidade jurídica segue o poder, não o precede."),
    (178, 3, "PODER_INVISIVEL", "O filósofo John Rawls propôs o 'véu da ignorância': para criar uma sociedade justa, imagina que não sabes qual posição vais ocupar nela — rico, pobre, maioria, minoria. O que escolherias? É um teste para separar o interesse de classe do princípio genuíno de justiça."),
    (178, 4, "PODER_INVISIVEL", "🧵 FIO: Broken Windows, sindicatos ilegais, Rawls. O que é que os três revelam sobre quem define as regras e quem as questiona?"),

    (179, 1, "PODER_INVISIVEL", "O 'social capital' de Putnam — as redes de confiança e reciprocidade que permitem que comunidades funcionem — está em declínio nas sociedades ocidentais desde os anos 70. Sem capital social, as pessoas são mais vulneráveis às instituições formais e ao mercado. A atomização social é o pré-requisito para o poder corporativo e estatal sem resistência."),
    (179, 2, "PODER_INVISIVEL", "Os conquistadores espanhóis no México tinham 500 homens contra impérios de milhões. Venceram não militarmente mas epidemiologicamente — as doenças que traziam mataram 90% das populações. O poder mais destrutivo da história não foi a espada; foi o vírus que os espanhóis nem sabiam que transportavam."),
    (179, 3, "PODER_INVISIVEL", "O 'exit, voice, loyalty' de Hirschman: quando uma instituição deteriora, tens três opções — sair, protestar, ou ficar leal. O poder usa a lealdade para neutralizar a voz e dificultar a saída. As instituições que tornam a saída cara e a voz ineficaz sobrevivem à sua própria incompetência."),
    (179, 4, "PODER_INVISIVEL", "🧵 FIO: Capital social, conquista epidémica, Hirschman. O que é que os três revelam sobre como o poder se mantém quando as alternativas desaparecem?"),

    (180, 1, "PODER_INVISIVEL", "O conceito de 'manufactured consent' de Chomsky e Herman: os media em democracias livres não precisam de ser controlados pelo estado para servir interesses de poder — são suficientes os filtros económicos, de propriedade, de publicidade e de acesso à informação oficial para produzir cobertura sistemicamente favorável ao poder existente."),
    (180, 2, "PODER_INVISIVEL", "Os índios Cherokees criaram o seu próprio sistema de escrita, constituição e governo nos anos 1820 — e foram expulsos das suas terras por Andrew Jackson de qualquer forma. A assimilação cultural e a adopção de formas ocidentais de poder não protegeu os Cherokees. O poder decide quais formas de poder reconhece como legítimas."),
    (180, 3, "PODER_INVISIVEL", "O 'principal-agent problem' em economia: quem tem o poder (o principal) delega em agentes cujos interesses podem divergir dos seus sem que o principal o perceba. Os accionistas delegam em CEOs que gerem para os seus próprios bónus. Os cidadãos delegam em políticos que gerem para os seus mandatos. O poder delegado escorrega."),
    (180, 4, "PODER_INVISIVEL", "🧵 FIO: Manufactured consent, Cherokees, principal-agent. O que é que os três revelam sobre os limites da representação como forma de poder partilhado?"),

    # =========================================================================
    # CATEGORIA 9: CORPO_E_MENTE — a biologia do comportamento (181-200)
    # =========================================================================

    (181, 1, "CORPO_E_MENTE", "O 'polyvagal theory' de Stephen Porges: o sistema nervoso autónomo tem três modos — segurança social (conexão), mobilização (luta/fuga), e imobilização (congelamento/colapso). O estado em que estás determina o que consegues pensar, sentir e fazer. Não podes aceder à criatividade ou à empatia plena num sistema nervoso em modo de ameaça."),
    (181, 2, "CORPO_E_MENTE", "O neurocientista Robert Sapolsky mostrou que os babuínos alfa mais agressivos tinham os piores perfis de saúde — mais cortisol crónico, mais doenças cardiovasculares, menos longevidade. A dominância através do medo é biologicamente cara para quem a exerce. O stress de manter posição através da intimidação deteriora o corpo."),
    (181, 3, "CORPO_E_MENTE", "Os estudos de 'embodied cognition' mostram que a postura física altera o pensamento: sentar direito produz pensamentos mais confiantes; segurar uma caneta entre os dentes (forçando a expressão de sorriso) torna piadas mais engraçadas; caminhar em círculos reduz o pensamento criativo. O corpo não é o veículo do pensamento — é parte do processo."),
    (181, 4, "CORPO_E_MENTE", "🧵 FIO: Polyvagal, babuínos alfa, embodied cognition. O que é que os três revelam sobre a relação entre o estado do teu corpo e a qualidade do teu pensamento?"),

    (182, 1, "CORPO_E_MENTE", "A 'gut-brain axis' — o eixo intestino-cérebro — é bidireccional: 90% das fibras do nervo vago vão do intestino para o cérebro, não o contrário. O intestino produz 95% da serotonina do corpo. O que comes literalmente altera a química do pensamento. A expressão 'intuição visceral' tem substrato neurológico real."),
    (182, 2, "CORPO_E_MENTE", "Os monges budistas que praticam meditação de compaixão (metta) mostram activação robusta e consistente do sistema de recompensa quando expostos a imagens de sofrimento alheio — o oposto do que acontece em não-meditadores, que mostram activação de stress. A prática deliberada reconfigura a resposta emocional ao nível neural."),
    (182, 3, "CORPO_E_MENTE", "William James e Carl Lange propuseram independentemente que as emoções são a percepção de estados corporais, não o contrário. Não tremes porque tens medo — tens medo porque percebes que estás a tremer. A emoção como interpretação do corpo. O trabalho corporal como acesso às emoções."),
    (182, 4, "CORPO_E_MENTE", "🧵 FIO: Gut-brain axis, monges e compaixão, James-Lange. O que é que os três revelam sobre onde as emoções realmente vivem?"),

    (183, 1, "CORPO_E_MENTE", "O 'sleep debt' — dívida de sono — não é recuperável de forma linear. Uma semana de 6 horas de sono produz défices cognitivos equivalentes a 24 horas sem dormir. E os próprios sujeitos privados de sono avaliam-se como funcionando normalmente. A privação de sono é a única condição que deteriora a capacidade de perceber a própria deterioração."),
    (183, 2, "CORPO_E_MENTE", "Os Hadza da Tanzânia dormem em média 6,5 horas por noite — menos do que os ocidentais — mas o seu sono é altamente eficiente e sincronizado com a luz natural. Não sofrem de insónia crónica. A insónia moderna pode ser uma doença de ambiente, não de biologia — um conflito entre o ritmo circadiano e a iluminação artificial."),
    (183, 3, "CORPO_E_MENTE", "O atleta que visualiza o gesto motor activa os mesmos circuitos neurais que o atleta que o executa fisicamente. A simulação mental não é preparação para o treino — é treino. O cérebro não distingue experiência vivida de experiência vividamente imaginada ao nível da consolidação neural."),
    (183, 4, "CORPO_E_MENTE", "🧵 FIO: Sleep debt, Hadza, visualização motora. O que é que os três revelam sobre as práticas físicas que mais impactam o teu desempenho?"),

    (184, 1, "CORPO_E_MENTE", "A 'hormese' — o princípio biológico em que doses pequenas de stress produzem adaptação positiva enquanto doses grandes produzem dano. O exercício é hormese: destrói fibras musculares em quantidade controlada e o corpo reconstrói-se mais forte. O jejum intermitente é hormese metabólica. A antifragilidade de Taleb é hormese aplicada a sistemas."),
    (184, 2, "CORPO_E_MENTE", "Os estudos de 'cold exposure' — exposição ao frio — mostram que mergulhos breves em água fria activam o sistema nervoso simpático, libertam norepinefrina (noradrenalina) e produzem estados de alerta e bem-estar duradouros. Wim Hof popularizou o mecanismo; a fisiologia confirma: o desconforto controlado é regulação do sistema nervoso."),
    (184, 3, "CORPO_E_MENTE", "A 'Window of Tolerance' em trauma: existe uma zona óptima de activação emocional dentro da qual a aprendizagem e a integração são possíveis. Acima (hiperactivação) ou abaixo (hipoactivação) dessa janela, o sistema de processamento colapsa. O crescimento genuíno só acontece dentro da janela — na aresta do desafio tolerável."),
    (184, 4, "CORPO_E_MENTE", "🧵 FIO: Hormese, cold exposure, Window of Tolerance. O que é que os três revelam sobre a dose certa de stress para crescer sem quebrar?"),

    (185, 1, "CORPO_E_MENTE", "O 'mirror neuron system' — neurónios que disparam tanto quando executas uma acção como quando a observas noutro — é a base neurológica da empatia, da imitação e da aprendizagem social. Aprendes por observação porque o teu cérebro simula internamente o que o outro faz. Ver alguém sofrer activa literalmente o teu sistema de dor."),
    (185, 2, "CORPO_E_MENTE", "Os estudos de 'interoception' — a percepção do interior do corpo — mostram que pessoas com maior capacidade interoceptiva tomam melhores decisões financeiras, têm mais empatia e melhor regulação emocional. Sentir o teu corpo com precisão é uma competência cognitiva, não apenas física."),
    (185, 3, "CORPO_E_MENTE", "A respiração é o único processo autonómico que podes controlar conscientemente. Por isso é a porta de entrada para o sistema nervoso autónomo: respiração lenta e profunda activa o parassimpático (repouso); respiração curta e rápida activa o simpático (alerta). Controlar a respiração é controlar o estado emocional em tempo real."),
    (185, 4, "CORPO_E_MENTE", "🧵 FIO: Mirror neurons, interoception, respiração. O que é que os três revelam sobre o corpo como instrumento de conhecimento e regulação?"),

    (186, 1, "CORPO_E_MENTE", "O 'runner's high' — o estado eufórico após exercício prolongado — foi durante décadas atribuído às endorfinas. Descobriu-se que as endorfinas não atravessam a barreira hematoencefálica. A causa real são os endocanabinóides — o sistema que os canabinóides também activam. O teu cérebro tem receptores para substâncias que imitam a cannabis porque as produz internamente durante o esforço."),
    (186, 2, "CORPO_E_MENTE", "A 'neuroplasticidade dependente de experiência' confirma que o cérebro adulto se reorganiza fisicamente em resposta a práticas repetidas. Os taxistas de Londres, que memorizam 25.000 ruas, têm hipocampos mensuravelmente maiores do que a população geral. O que praticas diariamente altera literalmente a arquitectura do teu cérebro."),
    (186, 3, "CORPO_E_MENTE", "O filósofo Maurice Merleau-Ponty argumentou que o corpo não é um objecto que habitamos — é o sujeito que somos. A percepção é corporal antes de ser mental. Quando andas de bicicleta, não tens uma representação mental de como equilibrar — o corpo sabe directamente. Há um conhecimento que é do corpo e não pode ser traduzido para linguagem."),
    (186, 4, "CORPO_E_MENTE", "🧵 FIO: Endocanabinóides, hipocampo dos taxistas, Merleau-Ponty. O que é que os três revelam sobre o corpo como sistema de conhecimento?"),

    (187, 1, "CORPO_E_MENTE", "O 'cortisol awakening response' — o pico de cortisol nos 30 minutos após acordar — é o sistema do corpo para preparar o dia. Luz natural amplifica o pico; telemóvel na cama substitui preparação física por activação de stress social. Como começas a manhã altera literalmente a química com que passas o dia."),
    (187, 2, "CORPO_E_MENTE", "A 'somatic marker hypothesis' de Damasio: as emoções funcionam como sinalizadores somáticos que orientam as decisões antes de a razão as processar. Um mau negócio produz um sinal visceral de repulsa antes de teres os argumentos. Ignorar os sinais somáticos em favor da análise pura produz sistematicamente piores decisões."),
    (187, 3, "CORPO_E_MENTE", "O 'chronic pain' — dor crónica — é em grande parte um fenómeno neurológico, não tecidual. O sistema nervoso central pode manter circuitos de dor activos muito depois da lesão original estar curada. A dor crónica é o cérebro a interpretar sinais como ameaça quando a ameaça já não existe. A percepção é mais real do que o estímulo."),
    (187, 4, "CORPO_E_MENTE", "🧵 FIO: Cortisol matinal, somatic markers, dor crónica. O que é que os três revelam sobre o corpo como sistema de processamento de informação antes da consciência?"),

    (188, 1, "CORPO_E_MENTE", "O 'microbiome' intestinal — os 38 triliões de bactérias no intestino — produz neurotransmissores, modula o sistema imune e influencia o humor. Pessoas com depressão têm perfis de microbioma distintos das sem depressão. Transplantes fecais de ratos calmos para ratos ansiosos reduzem a ansiedade. Quem és está parcialmente no teu intestino."),
    (188, 2, "CORPO_E_MENTE", "Os atletas de elite distinguem-se dos bons atletas não na capacidade máxima mas na 'recovery rate' — velocidade de recuperação entre esforços. A longevidade atlética é uma função da recuperação, não da intensidade. O mesmo princípio aplica-se ao trabalho criativo: o que diferencia os que sustentam a excelência não é o pico — é a base de recuperação."),
    (188, 3, "CORPO_E_MENTE", "A prática de 'non-sleep deep rest' (NSDR) — 20 minutos de relaxamento profundo acordado — mostrou-se tão eficaz quanto o sono de ondas lentas para consolidação de memória e recuperação motora. O descanso activo é uma competência, não uma ausência de actividade."),
    (188, 4, "CORPO_E_MENTE", "🧵 FIO: Microbioma, recovery rate, NSDR. O que é que os três revelam sobre o que sustenta o desempenho a longo prazo?"),

    (189, 1, "CORPO_E_MENTE", "O 'dopamine fast' — períodos deliberados de abstinência de estimulação de alta dopamina — não é sobre eliminar prazer. É sobre recalibrar a linha de base do sistema de recompensa. Quando a estimulação basal é alta, tudo o resto parece insuficiente. Baixar a linha de base torna o simples satisfatório novamente."),
    (189, 2, "CORPO_E_MENTE", "Os estudos de 'nature deficit disorder' de Richard Louv mostram que crianças com menos contacto com espaços naturais têm mais ansiedade, défice de atenção e depressão. A resposta ao ambiente natural — redução de cortisol, activação parassimpática — é biologicamente programada, não cultural. O corpo humano foi calibrado para ambientes que já não habitamos."),
    (189, 3, "CORPO_E_MENTE", "A 'allostatic load' — a acumulação de stress crónico ao longo do tempo — tem consequências fisiológicas mensuráveis: encurtamento de telómeros, inflamação sistémica, deterioração cognitiva. O stress não gerido não fica na mente — deposita-se literalmente no corpo como aceleração do envelhecimento."),
    (189, 4, "CORPO_E_MENTE", "🧵 FIO: Dopamine fast, nature deficit, allostatic load. O que é que os três revelam sobre o custo físico do ambiente em que vives?"),

    (190, 1, "CORPO_E_MENTE", "O 'social baseline theory' propõe que o sistema nervoso humano assume como estado padrão a presença de outros — e que a solidão activa o mesmo sistema neurológico que a dor física. Ser humano sozinho é biologicamente anómalo. A solidão não é uma preferência nem uma falha moral; é um sinal de privação tão real quanto a fome."),
    (190, 2, "CORPO_E_MENTE", "Os estudos de 'touch starvation' — privação de contacto físico — mostram aumentos de cortisol, deterioração imune e aumento de depressão. O toque social é uma necessidade biológica com mecanismos específicos: as fibras C-tactile respondem especificamente a toque afectivo suave e ligam-se directamente ao sistema de regulação emocional."),
    (190, 3, "CORPO_E_MENTE", "A 'exercise snacking' — intervalos de exercício de 1-5 minutos ao longo do dia — tem efeitos metabólicos e cognitivos comparáveis a sessões longas contínuas. O corpo não precisa de sessões longas; precisa de movimento frequente. A sedentariedade crónica com uma hora de ginásio pode ser mais prejudicial do que movimento moderado e contínuo."),
    (190, 4, "CORPO_E_MENTE", "🧵 FIO: Social baseline theory, touch starvation, exercise snacking. O que é que os três revelam sobre as necessidades físicas que a modernidade sistematicamente priva?"),

    # =========================================================================
    # CATEGORIA 10: TRIBOS_E_PERTENCA — o grupo que te faz e desfaz (191-210)
    # =========================================================================

    (191, 1, "TRIBOS_E_PERTENCA", "O 'minimal group paradigm' de Henri Tajfel: pessoas divididas aleatoriamente em grupos por preferências triviais — gosto por Klee vs Kandinsky — imediatamente favorecem o in-group e discriminam o out-group nas distribuições de recursos. Não precisas de história partilhada, inimigos comuns, ou interesses reais: a mera categorização cria lealdade tribal."),
    (191, 2, "TRIBOS_E_PERTENCA", "Os Nuer do Sudão do Sul têm um conceito de aliança segmental: o meu irmão contra o meu primo, o meu primo contra o estranho, o estranho contra o estrangeiro. O grupo de lealdade expande-se ou contrai-se dependendo do nível da ameaça externa. Não há uma tribo fixa — há múltiplas tribos que se activam consoante o contexto."),
    (191, 3, "TRIBOS_E_PERTENCA", "O estudo de Muzafer Sherif em Robbers Cave: dois grupos de rapazes num acampamento de verão, separados, rapidamente desenvolveram identidades grupais e hostilidade mútua. A solução foi criar objectivos que exigiam cooperação — o conflito dissolveu-se quando ambos os grupos precisaram um do outro. A rivalidade tribal é estrutural; pode ser reconfigurada por estrutura."),
    (191, 4, "TRIBOS_E_PERTENCA", "🧵 FIO: Tajfel, Nuer segmentares, Robbers Cave. O que é que os três revelam sobre a mecânica da pertença tribal e do conflito entre grupos?"),

    (192, 1, "TRIBOS_E_PERTENCA", "O 'outgroup homogeneity effect': vemos o nosso grupo como diverso e nuançado; vemos o grupo adversário como homogéneo — 'todos são iguais'. Este viés é simétrico: o out-group vê-nos da mesma forma. A desumanização do outro começa precisamente quando o transformamos de pessoa complexa em membro indistinto de categoria."),
    (192, 2, "TRIBOS_E_PERTENCA", "As tribos de caçadores-recolectores que sobreviveram tinham entre 50-150 membros — o número de Dunbar. Grupos maiores fragmentavam-se. A coesão social máxima tem um limite biológico. As instituições que tentam criar coesão para além desse limite precisam de narrativas abstractas — nação, deus, ideologia — para compensar o que o contacto pessoal já não garante."),
    (192, 3, "TRIBOS_E_PERTENCA", "Brené Brown depois de anos a estudar vergonha e vulnerabilidade chegou à conclusão de que a pertença genuína requer a capacidade de pertencer a ti próprio primeiro. 'Fitting in' — conformar-se ao grupo para ser aceite — é o oposto da pertença. A pertença real não requer abandonar quem és; exige apresentá-lo."),
    (192, 4, "TRIBOS_E_PERTENCA", "🧵 FIO: Outgroup homogeneity, limite de Dunbar, Brené Brown. O que é que os três revelam sobre a tensão entre pertença genuína e conformidade?"),

    (193, 1, "TRIBOS_E_PERTENCA", "A 'contact hypothesis' de Gordon Allport: o preconceito inter-grupal diminui quando membros dos dois grupos têm contacto em condições de igualdade de estatuto, objectivos comuns, e suporte institucional. Não é suficiente coexistir — as condições estruturais do contacto determinam o seu efeito. A diversidade sem estrutura pode reforçar os preconceitos em vez de os dissolver."),
    (193, 2, "TRIBOS_E_PERTENCA", "Os Piraha da Amazónia não têm memória colectiva para além de duas gerações. Sem mitos de origem, sem ancestrais, sem fundação tribal narrativa. São talvez o único grupo humano com identidade tribal sem história. A pertença pode existir sem passado — mas precisará de presente constante."),
    (193, 3, "TRIBOS_E_PERTENCA", "A 'homophily' — a tendência para associarmo-nos a pessoas similares a nós — é um dos padrões mais robustos nas redes sociais humanas. Amizades, casamentos, colaborações profissionais — todos tendem fortemente para a similaridade. As redes homofílicas são confortáveis e limitantes: confirmam o que já sabes, raramente te surpreendem."),
    (193, 4, "TRIBOS_E_PERTENCA", "🧵 FIO: Contact hypothesis, Piraha sem passado, homophily. O que é que os três revelam sobre as condições que criam pertença sem eliminar diversidade?"),

    (194, 1, "TRIBOS_E_PERTENCA", "O 'social comparison theory' de Festinger: avaliamos as nossas opiniões e capacidades comparando-nos com outros. A comparação ascendente — com os melhores — motiva ou deprime dependendo de se a distância parece superável. A comparação descendente — com quem está pior — reconforta mas não motiva. O grupo de referência determina a tua auto-avaliação."),
    (194, 2, "TRIBOS_E_PERTENCA", "Os guerreiros Massai do Quénia passam por um ritual de iniciação que inclui ser circuncidado sem anestesia em público — e demonstrar impassibilidade absoluta. O ritual não é apenas sobre dor; é sobre a transformação pública de identidade: deixas de ser rapaz e tornas-te guerreiro perante a tribo. Sem testemunhas, a transformação não acontece."),
    (194, 3, "TRIBOS_E_PERTENCA", "O 'groupthink' de Irving Janis — identificado ao analisar a Baía dos Porcos — é a tendência de grupos coesos suprimir a dissidência interna para manter harmonia. O grupo acredita na sua invulnerabilidade, produz auto-censura, e não questiona premissas fundamentais. A coesão excessiva é tão perigosa para o pensamento grupal como a descoesão."),
    (194, 4, "TRIBOS_E_PERTENCA", "🧵 FIO: Comparação social, iniciação Massai, groupthink. O que é que os três revelam sobre o preço e o valor de pertencer a um grupo?"),

    (195, 1, "TRIBOS_E_PERTENCA", "O 'ostracismo' — a exclusão social — activa o mesmo sistema neurológico que a dor física. Os estudos de cyberball mostram que ser excluído num jogo de computador com estranhos produz sofrimento real e mensurável, independentemente de se saber que os outros são bots. O cérebro interpreta exclusão social como ameaça de sobrevivência porque durante a maior parte da história humana era."),
    (195, 2, "TRIBOS_E_PERTENCA", "Os Yąnomamö da Amazónia vivem em aldeias de 40-300 pessoas em constante ciclo de aliança, traição, fissão e fusão. As aldeias crescem até ao ponto em que os conflitos internos as fragmentam em duas. A tribo não é estável — é um processo dinâmico de agregação e desagregação determinado pela tensão entre cooperação e conflito."),
    (195, 3, "TRIBOS_E_PERTENCA", "O 'weak ties' de Mark Granovetter: as tuas amizades mais próximas têm acesso à mesma informação que tu; são as relações fracas — conhecidos, colegas de trabalho de outros sectores — que te trazem oportunidades, perspectivas e recursos novos. A fronteira da tribo é onde está o crescimento; o interior é onde está o conforto."),
    (195, 4, "TRIBOS_E_PERTENCA", "🧵 FIO: Ostracismo e dor, Yąnomamö, weak ties. O que é que os três revelam sobre o preço do pertencer e o valor das fronteiras da tribo?"),

    (196, 1, "TRIBOS_E_PERTENCA", "O 'sacred values' de Scott Atran: certos valores de grupo tornam-se 'sagrados' — não negociáveis, não sujeitos a trocas pragmáticas. Propor uma compensação monetária por algo sagrado não é apenas ineficaz — é insultuoso e intensifica a resistência. O activismo eficaz precisa de entender o que é sagrado para o outro lado."),
    (196, 2, "TRIBOS_E_PERTENCA", "Os Amish usam um processo chamado 'Rumspringa' — período em que os jovens são encorajados a experienciar o mundo exterior antes de decidir se ficam na comunidade. A taxa de permanência é de 80-90%. A pertença escolhida depois de ter visto as alternativas é mais robusta do que a pertença sem escolha."),
    (196, 3, "TRIBOS_E_PERTENCA", "A 'collective effervescence' de Durkheim — o estado de excitação e unidade que experiencias em rituais colectivos: concertos, protestos, eventos desportivos, celebrações religiosas — é a fonte sociológica do sentido religioso e da coesão social. Não é ilusão ou manipulação; é a experiência genuína de ser parte de algo maior que o self individual."),
    (196, 4, "TRIBOS_E_PERTENCA", "🧵 FIO: Sacred values, Rumspringa, collective effervescence. O que é que os três revelam sobre as condições que criam pertença genuína e durável?"),

    (197, 1, "TRIBOS_E_PERTENCA", "O 'intergroup threat theory': os grupos percepcionam ameaças de outros grupos em quatro categorias — realistas (recursos), simbólicas (valores), ansiedade inter-grupal, e estereótipos negativos. O conflito entre grupos raramente é sobre o que parece ser; é quase sempre sobre qual destas ameaças está activa."),
    (197, 2, "TRIBOS_E_PERTENCA", "Os índios Hopi constroem aldeias nos topos de mesas no Arizona há séculos — sem recursos visíveis, em terreno árido. A razão é defensiva: a aldeia em altitude é mais fácil de defender do que a mais fértil no vale. A tribo que sobreviveu escolheu frequentemente o difícil mas seguro em vez do fácil mas vulnerável."),
    (197, 3, "TRIBOS_E_PERTENCA", "A 'diversidade funcional' vs 'diversidade demográfica': equipas com pessoas de backgrounds diferentes mas funções similares produzem mais conflito sem mais criatividade; equipas com funções complementares diferentes — mesmo com backgrounds similares — produzem melhores soluções. A diversidade que conta é a de perspectivas sobre o problema, não apenas de origem."),
    (197, 4, "TRIBOS_E_PERTENCA", "🧵 FIO: Ameaças inter-grupais, Hopi em altitude, diversidade funcional. O que é que os três revelam sobre o que realmente une e divide grupos?"),

    (198, 1, "TRIBOS_E_PERTENCA", "O 'sociometer theory' de Mark Leary: a auto-estima é um indicador do nível de inclusão social — não uma propriedade independente da mente. Quando sentes baixa auto-estima, o teu sistema está a sinalizar que o teu estatuto dentro do grupo está em risco. A auto-estima é um instrumento de navegação social, não uma medida de valor absoluto."),
    (198, 2, "TRIBOS_E_PERTENCA", "Os Zapatistas do México usam máscaras como identidade colectiva — cada membro, incluindo o Subcomandante Marcos, é 'Marcos' quando usa a máscara. A identidade individual dissolve-se na identidade do movimento. A máscara como tecnologia de criação de sujeito colectivo em vez de individual."),
    (198, 3, "TRIBOS_E_PERTENCA", "O 'free rider problem' — a tendência para membros de grupos beneficiarem dos bens colectivos sem contribuir para eles — é o problema central da cooperação. As sociedades resolveram-no com normas de vergonha, reputação e punição. O que mantém grupos funcionais não é altruísmo; é a vigilância social da contribuição."),
    (198, 4, "TRIBOS_E_PERTENCA", "🧵 FIO: Sociometer, Zapatistas, free rider. O que é que os três revelam sobre a mecânica da cooperação e da lealdade grupal?"),

    (199, 1, "TRIBOS_E_PERTENCA", "O 'terror management theory' aplicado ao tribalismo: quando somos lembrados da nossa mortalidade, aumenta a hostilidade ao out-group e a lealdade ao in-group. O tribalismo intensifica-se quando a ameaça existencial é activada. O populismo surge consistentemente em períodos de ansiedade colectiva — não de pobreza, mas de incerteza sobre o futuro."),
    (199, 2, "TRIBOS_E_PERTENCA", "Os Aborígenes australianos têm o conceito de 'country' — não como posse mas como relação. Cada pessoa pertence a uma área geográfica específica e tem responsabilidades de custódia. A pertença não é a um grupo de pessoas; é a um lugar. A identidade tribal como relação com o território."),
    (199, 3, "TRIBOS_E_PERTENCA", "O filósofo Kwame Anthony Appiah propõe o 'cosmopolitismo enraizado': pertencer a uma comunidade local, cultural e histórica específica enquanto se mantém aberto e responsável para com a humanidade alargada. Não universalismo abstracto nem tribalismo fechado — pertença múltipla e negociada."),
    (199, 4, "TRIBOS_E_PERTENCA", "🧵 FIO: Terror management e tribos, country aborígene, Appiah. O que é que os três revelam sobre a relação entre pertença e abertura ao diferente?"),

    (200, 1, "TRIBOS_E_PERTENCA", "A 'norm of reciprocity' — a expectativa profundamente arraigada de retribuição — é o cimento da cooperação social. Robert Cialdini mostrou que dar algo primeiro, mesmo que não pedido, cria obrigação de retribuição mesmo em estranhos. A generosidade estratégica é tão eficaz quanto a genuína para activar reciprocidade. O que é dado cria laços."),
    (200, 2, "TRIBOS_E_PERTENCA", "Os estudos de 'mortality salience' mostram que quando pensamos na morte, aumenta a preferência por líderes carismáticos e protectores em vez de líderes competentes e técnicos. O medo activa a procura de figuras parentais no liderança. O demagogo prospera em períodos de ansiedade existencial colectiva — a oferta responde à necessidade."),
    (200, 3, "TRIBOS_E_PERTENCA", "Georg Simmel identificou o 'stranger' — o estrangeiro que chegou mas não partiu, que pertence e não pertence simultaneamente — como uma figura sociológica produtora de objectividade. Por não pertencer completamente a nenhum grupo, o estrangeiro vê o que os membros não vêem. A marginalidade como posição epistemológica privilegiada."),
    (200, 4, "TRIBOS_E_PERTENCA", "🧵 FIO: Reciprocidade, medo e liderança, Simmel o estrangeiro. O que é que os três revelam sobre as forças que criam e exploram a necessidade de pertença?"),

    # =========================================================================
    # CATEGORIA 11: PARADOXOS_E_DILEMAS — onde a lógica dobra (201-215)
    # =========================================================================

    (201, 1, "PARADOXOS_E_DILEMAS", "O paradoxo de Zenão de Aquiles e a tartaruga: Aquiles dá à tartaruga 100 metros de vantagem. Cada vez que Aquiles percorre a distância que os separa, a tartaruga avançou um pouco. Logicamente, Aquiles nunca a ultrapassa. Empiricamente, ultrapassa sempre. O paradoxo não nega a corrida; nega que o infinito possa ser somado desta forma. A lógica correcta pode produzir conclusões erradas."),
    (201, 2, "PARADOXOS_E_DILEMAS", "O paradoxo do sorites — o paradoxo do montão: um grão de areia não é um montão; adicionar um grão a um não-montão não faz um montão. Portanto, nenhuma quantidade de grãos é um montão. O paradoxo ataca todos os conceitos vagos — ricos, velhos, carecas, altos. A linguagem quotidiana é constitutivamente vaga e funciona na mesma."),
    (201, 3, "PARADOXOS_E_DILEMAS", "O paradoxo do mentiroso: 'Esta frase é falsa.' Se é verdadeira, é falsa; se é falsa, é verdadeira. Bertrand Russell formalizou o problema em teoria de conjuntos: o conjunto de todos os conjuntos que não se contêm a si próprios. Gödel usou uma versão deste paradoxo para provar que sistemas lógicos suficientemente complexos contêm verdades indemonstráveis dentro do sistema."),
    (201, 4, "PARADOXOS_E_DILEMAS", "🧵 FIO: Zenão, sorites, paradoxo do mentiroso. O que é que os três revelam sobre os limites da lógica formal para capturar a realidade?"),

    (202, 1, "PARADOXOS_E_DILEMAS", "O dilema do prisioneiro: dois suspeitos são interrogados separadamente. Se ambos cooperam (ficam calados), pena mínima para os dois. Se um trai e o outro cala, o traidor fica livre e o calado tem pena máxima. Se ambos traient, pena intermédia para os dois. A lógica individual racional produz colectivamente o pior resultado."),
    (202, 2, "PARADOXOS_E_DILEMAS", "O paradoxo de Abilene: um grupo decide ir a Abilene porque cada membro assume que os outros querem ir — ninguém quer ir mas ninguém diz. O consenso aparente forma-se em torno de uma opção que ninguém prefere. Grupos tomam decisões que nenhum membro individualmente aprovaria. A dinâmica colectiva pode contrariar a preferência individual de todos."),
    (202, 3, "PARADOXOS_E_DILEMAS", "A 'tragedy of the commons' de Garrett Hardin: se um recurso comum é livre de usar, cada utilizador racional usa o máximo possível, destruindo o recurso para todos. Soluções: privatização, regulação, ou — como mostrou Elinor Ostrom (Prémio Nobel) — gestão comunitária com normas locais. O mercado e o estado não são as únicas soluções para o problema colectivo."),
    (202, 4, "PARADOXOS_E_DILEMAS", "🧵 FIO: Dilema do prisioneiro, paradoxo de Abilene, tragedy of the commons. O que é que os três revelam sobre a diferença entre racionalidade individual e resultado colectivo?"),

    (203, 1, "PARADOXOS_E_DILEMAS", "O paradoxo da tolerância de Karl Popper: uma sociedade tolerante ilimitada será destruída pela intolerância se não for intolerante com os intolerantes. A tolerância tem de ser intolerante com a sua própria negação para sobreviver. Aplicado ao debate: aceitar todas as posições como igualmente válidas destrói a capacidade de distinguir o verdadeiro do falso."),
    (203, 2, "PARADOXOS_E_DILEMAS", "O paradoxo do controlo: quanto mais tentas controlar o resultado de uma situação social, mais comportamento de resistência activas nos outros. Os estudos de psicologia da reactância confirmam: dizer às pessoas que não podem fazer algo aumenta o desejo de fazê-lo. O controlo excessivo gera o oposto do que pretende."),
    (203, 3, "PARADOXOS_E_DILEMAS", "O paradoxo de Fermi: se o universo tem 13.8 mil milhões de anos e é vasto o suficiente para conter biliões de planetas habitáveis, onde estão as civilizações extraterrestres? O silêncio do universo é desconcertante. As respostas vão de 'estamos sós' a 'civilizações avançadas auto-destroem-se' a 'já cá estão e não reparámos'. O silêncio pode ser o dado mais importante."),
    (203, 4, "PARADOXOS_E_DILEMAS", "🧵 FIO: Paradoxo da tolerância, reactância, Fermi. O que é que os três revelam sobre os limites do controlo e da racionalidade?"),

    (204, 1, "PARADOXOS_E_DILEMAS", "O dilema do elétrico: um elétrico descontrolado vai matar cinco pessoas. Podes desviar para uma via onde matará uma. Deves desviar? A maioria diz que sim. Variante: podes empurrar uma pessoa de uma ponte para parar o elétrico e salvar cinco. A maioria diz que não. Mesma aritmética, juízo moral oposto. A ética não é calculismo consistente; é intuição com racionalização posterior."),
    (204, 2, "PARADOXOS_E_DILEMAS", "O paradoxo da escolha racional em democracia: Kenneth Arrow provou matematicamente que é impossível criar um sistema de votação que converta preferências individuais em preferências colectivas de forma consistente e justa. Toda a democracia viola pelo menos um critério de fairness. Não há sistema de agregação de preferências perfeito — só trade-offs."),
    (204, 3, "PARADOXOS_E_DILEMAS", "O paradoxo da auto-consciência: pensar sobre como te comportas altera o comportamento. Um músico que pensa nos dedos enquanto toca executa pior. Um atleta que analisa cada passo durante a corrida abranda. A competência incorporada requer a suspensão da auto-monitorização. Pensar demasiado sobre o que fazes bem destrói o que fazes bem."),
    (204, 4, "PARADOXOS_E_DILEMAS", "🧵 FIO: Dilema do elétrico, Arrow, auto-consciência. O que é que os três revelam sobre a inconsistência do julgamento humano perante dilemas reais?"),

    (205, 1, "PARADOXOS_E_DILEMAS", "O paradoxo da prevenção: quanto mais eficazmente uma vacina previne uma doença, menos a doença é visível, e mais cresce o cepticismo sobre a necessidade da vacina. O sucesso do sistema de saúde pública cria as condições para a sua recusa. A prevenção invisível é sempre politicamente vulnerável — o problema que não vês parece não existir."),
    (205, 2, "PARADOXOS_E_DILEMAS", "O paradoxo de Moravec: as coisas que são fáceis para humanos são difíceis para máquinas; as coisas difíceis para humanos são fáceis para máquinas. A IA derrota campeões mundiais de xadrez mas não consegue dobrar uma toalha. O que parece trivial — andar, ver, conversar — é computacionalmente extraordinário; o que parece difícil — calcular, memorizar — é trivial."),
    (205, 3, "PARADOXOS_E_DILEMAS", "O paradoxo de Epicuro sobre o mal e Deus: se Deus é omnipotente, omnisciente e bom, por que existe o sofrimento? As respostas teológicas — livre-arbítrio, crescimento espiritual, mistério divino — são velhas como o problema. O que é philosophicamente interessante não é a resposta mas que o problema persista como problema para as pessoas que acreditam em todas as respostas."),
    (205, 4, "PARADOXOS_E_DILEMAS", "🧵 FIO: Paradoxo da prevenção, Moravec, problema do mal. O que é que os três revelam sobre os paradoxos que emergem quando os sistemas funcionam bem?"),

    (206, 1, "PARADOXOS_E_DILEMAS", "O paradoxo de Simpson: uma tendência que aparece em todos os sub-grupos de um conjunto de dados pode desaparecer ou inverter-se quando os dados são agregados. Um tratamento médico pode ser superior em todos os sub-grupos de doentes e inferior na população total. Os dados agregados mentem sobre os dados desagregados. A escala de análise determina a conclusão."),
    (206, 2, "PARADOXOS_E_DILEMAS", "O paradoxo do crescimento pessoal: aceitar-te completamente como és é a condição para mudar; a recusa de te aceitar é o que impede a mudança. Carl Rogers descobriu empiricamente o que o budismo ensina conceptualmente: a transformação genuína requer aceitação radical do ponto de partida. A mudança forçada a partir da auto-rejeição raramente dura."),
    (206, 3, "PARADOXOS_E_DILEMAS", "O 'bootstrap paradox' na física teórica: um objecto ou informação que viaja no tempo pode não ter origem — o livro que recebes do futuro e que copias e envias para o passado nunca foi escrito por ninguém. A informação existe num loop causal sem criador original. Onde está o criador se o loop é perfeito?"),
    (206, 4, "PARADOXOS_E_DILEMAS", "🧵 FIO: Paradoxo de Simpson, crescimento por aceitação, bootstrap paradox. O que é que os três revelam sobre como a escala e a perspectiva alteram a verdade?"),

    (207, 1, "PARADOXOS_E_DILEMAS", "O paradoxo da expertise: quanto mais sabes sobre um domínio, mais claramente vês o que não sabes — e portanto mais incerto te tornas. Os iniciantes são confiantes; os especialistas são cautelosos. A modéstia epistémica — dizer 'não sei' mais frequentemente — é o marcador da expertise real, não da sua ausência."),
    (207, 2, "PARADOXOS_E_DILEMAS", "O 'observer effect' em mecânica quântica: o acto de medir uma partícula altera o seu estado. Não por limitação técnica — por princípio físico fundamental. O universo, ao nível quântico, não tem propriedades definidas independentemente de quem as mede. O observador é parte do sistema observado. A objectividade absoluta é fisicamente impossível."),
    (207, 3, "PARADOXOS_E_DILEMAS", "O paradoxo de Epimênides, o Cretense: 'Todos os cretenses mentem.' Se Epimênides mente, a afirmação é verdadeira; se é verdadeira, ele mente ao dizê-la. A auto-referência cria loops que não têm resolução dentro do sistema. Gödel formalizou isto: um sistema suficientemente poderoso não pode provar a sua própria consistência."),
    (207, 4, "PARADOXOS_E_DILEMAS", "🧵 FIO: Paradoxo da expertise, observer effect, Epimênides-Gödel. O que é que os três revelam sobre os limites do conhecimento do sistema pelo sistema?"),

    (208, 1, "PARADOXOS_E_DILEMAS", "O paradoxo da liberdade e da estrutura no jazz: os músicos de jazz só conseguem improvisar livremente porque dominaram profundamente a teoria harmónica, as progressões de acordes, as convenções do género. A liberdade criativa máxima existe dentro de — e graças a — uma estrutura totalmente interiorizada. A libertação da regra requer o domínio completo da regra."),
    (208, 2, "PARADOXOS_E_DILEMAS", "O paradoxo de Hempel: 'Todos os corvos são negros' é confirmada por corvos negros. Mas logicamente também é confirmada por qualquer coisa não-negra e não-corvo — um sapato vermelho é evidência de que todos os corvos são negros porque se não fosse negro não seria corvo. A lógica indutiva estrita produz conclusões absurdas."),
    (208, 3, "PARADOXOS_E_DILEMAS", "O 'banality paradox' da compaixão: Peter Singer argumenta que se podes evitar algo mau sem sacrificar nada de moral importância comparável, deves fazê-lo. Se isto é correcto, a maioria das pessoas moralmente activas deveria dar até ao ponto de igualar a utilidade marginal dos mais pobres. Quase ninguém faz isso. Ou o princípio está errado ou quase todos somos moralmente inconsistentes."),
    (208, 4, "PARADOXOS_E_DILEMAS", "🧵 FIO: Liberdade no jazz, paradoxo de Hempel, Singer. O que é que os três revelam sobre as contradições internas dos sistemas que usas para pensar?"),

    # =========================================================================
    # CATEGORIA 12: ARQUETIPOS_E_SOMBRA — Jung, mitos e o que negas (209-223)
    # =========================================================================

    (209, 1, "ARQUETIPOS_E_SOMBRA", "Carl Jung identificou a 'Sombra' como o repositório de tudo o que rejeitas em ti próprio e projectas nos outros. O que mais te irrita numa pessoa pode ser o espelho do que suprimiste em ti. O trabalho com a Sombra não é eliminar as partes escuras — é integrá-las. A energia da Sombra não integrada vaza em comportamentos que não reconheces como teus."),
    (209, 2, "ARQUETIPOS_E_SOMBRA", "O mito de Ícaro é frequentemente lido como 'não sejas ambicioso'. Mas a instrução de Dédalo era voar nem muito alto nem muito baixo — a morte de Ícaro veio da combinação de voar alto demais E de cera como material de construção. A lição não é sobre ambição; é sobre a inadequação dos materiais para o nível da ambição. O problema não era o sonho — era a engenharia."),
    (209, 3, "ARQUETIPOS_E_SOMBRA", "A 'Persona' de Jung — a máscara social que usamos para o mundo — torna-se problema quando confundimos a máscara com a pessoa. A crise de identidade de meia-idade que Jung descreveu é frequentemente o colapso de uma Persona que nunca foi realmente o self — a carreira, o papel social, a reputação — e o encontro assustador com o que está por baixo."),
    (209, 4, "ARQUETIPOS_E_SOMBRA", "🧵 FIO: Sombra de Jung, Ícaro, Persona. O que é que os três revelam sobre as partes de ti que rejeitas mas que contêm energia essencial?"),

    (210, 1, "ARQUETIPOS_E_SOMBRA", "O arquétipo do 'Trickster' — o trapaceiro, o palhaço, o perturbador de ordem — existe em quase todas as mitologias: Loki nos Vikings, Eshu nos Yoruba, Coyote nos Nativos Americanos, Hermes nos Gregos. O Trickster não é o vilão; é o agente de mudança que viola regras para abrir espaço para o novo. A cultura precisa do Trickster tanto quanto da ordem."),
    (210, 2, "ARQUETIPOS_E_SOMBRA", "O mito de Perséfone — raptada para o submundo, torna-se rainha do submundo, e retorna trazendo a primavera — é um mito de iniciação feminina. A descida ao submundo não é punição; é a necessidade de conhecer o escuro para se tornar inteira. Toda a transformação profunda requer uma descida antes da ascensão."),
    (210, 3, "ARQUETIPOS_E_SOMBRA", "Joseph Campbell descreveu a 'jornada do herói' como o padrão narrativo universal: chamada à aventura, recusa, encontro com o mentor, travessia do limiar, provações, revelação, transformação, retorno. O padrão não é sobre aventura externa — é sobre a transformação psicológica que a aventura exige. O herói que regressa não é a mesma pessoa que partiu."),
    (210, 4, "ARQUETIPOS_E_SOMBRA", "🧵 FIO: Trickster, Perséfone, jornada do herói. O que é que os três revelam sobre os padrões de transformação que reconheces na tua própria vida?"),

    (211, 1, "ARQUETIPOS_E_SOMBRA", "O complexo de Édipo não é sobre desejo literal pela mãe — é sobre o padrão psicológico de querer ocupar o lugar do pai, de resistir à autoridade, e de eventualmente integrar a lei paterna sem ser destruído por ela. A resolução saudável não é matar o pai — é tornar-se adulto sem precisar de o fazer."),
    (211, 2, "ARQUETIPOS_E_SOMBRA", "O mito de Narciso não é sobre vaidade — é sobre incapacidade de amar o outro. Narciso não conseguia reconhecer o reflexo como si próprio e ficou preso na contemplação de um outro que era ele. A tragédia não é o amor próprio; é a confusão entre self e outro que torna a relação genuína impossível."),
    (211, 3, "ARQUETIPOS_E_SOMBRA", "A 'anima' e o 'animus' de Jung — os aspectos femininos no psiquismo masculino e masculinos no feminino — são o ponto de contacto com o inconsciente. Quando te apaixonas de forma intensa e inexplicável, estás frequentemente a projectar a anima/animus na pessoa real. O que amamos primeiro no outro pode ser a nossa própria dimensão interior ainda não integrada."),
    (211, 4, "ARQUETIPOS_E_SOMBRA", "🧵 FIO: Édipo adulto, Narciso, anima/animus. O que é que os três revelam sobre os padrões relacionais que repetes sem perceber porquê?"),

    (212, 1, "ARQUETIPOS_E_SOMBRA", "O arquétipo do 'Senex' — o velho sábio — e o seu oposto sombreado, o tirano, são dois lados da mesma energia de autoridade e ordem. A sabedoria que não aceita ser questionada torna-se tirania. A autoridade legítima requer a capacidade de reconhecer o seu próprio limite. O mentor que não deixa o discípulo partir tornou-se jailer."),
    (212, 2, "ARQUETIPOS_E_SOMBRA", "O mito de Prometeu — que roubou o fogo aos deuses para o dar aos humanos e foi eternamente punido por isso — é o arquétipo do criador que transgride para dar. A inovação, a arte radical, a filosofia que desafia — tudo partilha a estrutura prometaica: roubar algo ao sagrado para enriquecer o humano e pagar o preço dessa transgressão."),
    (212, 3, "ARQUETIPOS_E_SOMBRA", "O 'inflation' psicológica de Jung — quando alguém se identifica com um arquétipo, acreditando ser literalmente o Herói, o Salvador, ou o Iluminado — é uma forma de possessão pelo inconsciente colectivo. A grandiosidade não é alto valor próprio; é o ego incapaz de se distinguir do arquétipo que o atravessou."),
    (212, 4, "ARQUETIPOS_E_SOMBRA", "🧵 FIO: Senex vs tirano, Prometeu, inflation junguiana. O que é que os três revelam sobre o que acontece quando a energia arquetípica não é integrada?"),

    (213, 1, "ARQUETIPOS_E_SOMBRA", "O 'scapegoat mechanism' de René Girard: as comunidades resolvem a violência interna encontrando um bode expiatório — uma vítima que é unanimemente culpabilizada e cuja eliminação restaura temporariamente a ordem social. O mecanismo funciona porque une o grupo contra o excluído. O linchamento não é irracionalidade — é lógica social de gestão de violência."),
    (213, 2, "ARQUETIPOS_E_SOMBRA", "O mito de Teseu e o Minotauro: o monstro no labirinto não é o inimigo — é a parte de si próprio que Minos recusou integrar. O Minotauro nasce da vergonha de Pasífae e do orgulho de Minos perante Poseidon. O que confinamos no labirinto da mente e alimentamos periodicamente é mais perigoso do que o que enfrentamos."),
    (213, 3, "ARQUETIPOS_E_SOMBRA", "O 'return of the repressed' de Freud: o que suprimimos não desaparece — regressa deformado em sintomas, sonhos, lapsos, comportamentos compulsivos. A repressão não elimina o conteúdo; apenas muda a forma como ele aparece. O que empurras para baixo com mais força regressa pela janela."),
    (213, 4, "ARQUETIPOS_E_SOMBRA", "🧵 FIO: Scapegoat de Girard, Minotauro, retorno do reprimido. O que é que os três revelam sobre o que acontece ao que recusas reconhecer em ti?"),

    (214, 1, "ARQUETIPOS_E_SOMBRA", "O arquétipo do 'Puer Aeternus' — o eterno jovem — é a recusa de crescer, de comprometer-se, de aceitar a limitação da escolha. A beleza e a criatividade do Puer sem o crescimento do Senex produz um adulto biologicamente maduro que vive em potencial infinito e acção nenhuma. A outra face: o Senex sem o Puer é rigidez sem vida."),
    (214, 2, "ARQUETIPOS_E_SOMBRA", "O mito de Orfeu: desceu ao Hades para recuperar Eurídice, com a única condição de não olhar para trás no caminho de volta. Olhou. A interpretação freudiana: o amor que não consegue tolerar a ausência do objecto amado destrói o que tenta salvar. A psicanalítica: a necessidade de confirmar o que acreditas destrói o que é contingente à tua crença."),
    (214, 3, "ARQUETIPOS_E_SOMBRA", "A 'individuation' de Jung — o processo de tornar-se inteiro integrando as oposições internas — não é um destino que se alcança mas um processo que nunca termina. O self integrado não é um estado de harmonia permanente; é a capacidade de habitar a tensão entre opostos sem os colapsar num ou noutro. A maturidade psicológica é tolerância à complexidade interna."),
    (214, 4, "ARQUETIPOS_E_SOMBRA", "🧵 FIO: Puer Aeternus, Orfeu, individuação. O que é que os três revelam sobre o processo de integração das tuas contradições internas?"),

    (215, 1, "ARQUETIPOS_E_SOMBRA", "O arquétipo do 'Ferido' — a ferida que se torna dom — é representado em Quíron, o centauro que foi ferido por uma flecha envenenada incurável e que, pela sua própria experiência da dor, se tornou o maior curador da mitologia grega. A ferida que não pode ser curada torna-se o acesso à sabedoria sobre o sofrimento alheio. O terapeuta mais eficaz é frequentemente o que sobreviveu ao que trata."),
    (215, 2, "ARQUETIPOS_E_SOMBRA", "O mito da Medusa: qualquer olhar directo para ela petrificava. Perseu venceu-a usando o escudo como espelho — vendo-a apenas indirectamente. As coisas que não consegues encarar directamente — a tua própria mortalidade, as tuas falhas mais profundas, a tua raiva — só podem ser abordadas obliquamente, por reflexo, por metáfora, por arte."),
    (215, 3, "ARQUETIPOS_E_SOMBRA", "O 'collective shadow' de uma cultura — os aspectos que uma civilização inteira recusa ver em si própria — manifesta-se periodicamente em explosões de violência, em bodes expiatórios colectivos, em guerras que 'ninguém queria'. Hitler foi possível não porque os Alemães fossem monstros — mas porque a Sombra colectiva encontrou uma figura que a expressava enquanto eles fingiam que não era deles."),
    (215, 4, "ARQUETIPOS_E_SOMBRA", "🧵 FIO: Quíron o ferido, Medusa e o espelho, sombra colectiva. O que é que os três revelam sobre o que a cultura recusa ver em si mesma — e o que isso te faz?"),

    # =========================================================================
    # CATEGORIA 13: SISTEMAS_E_COMPLEXIDADE — como o mundo realmente funciona (216-238)
    # =========================================================================

    (216, 1, "SISTEMAS_E_COMPLEXIDADE", "O 'butterfly effect' de Edward Lorenz: em sistemas caóticos, pequenas diferenças nas condições iniciais produzem resultados radicalmente divergentes a longo prazo. Lorenz descobriu isso acidentalmente ao arredondar um número por três casas decimais numa simulação meteorológica. A imprevisibilidade não é ignorância — é uma propriedade do sistema."),
    (216, 2, "SISTEMAS_E_COMPLEXIDADE", "Os mercados financeiros não são sistemas caóticos no sentido de Lorenz — são sistemas complexos adaptativos: os agentes aprendem, adaptam, e as suas próprias acções alteram o sistema que tentam prever. Toda a estratégia de investimento que funciona atrai imitadores que a destroem. O sistema evolui mais rápido do que os modelos que tentam capturá-lo."),
    (216, 3, "SISTEMAS_E_COMPLEXIDADE", "Donella Meadows identificou os 'leverage points' — os pontos de alavancagem em sistemas complexos onde pequenas intervenções produzem grandes mudanças. O mais poderoso não é ajustar parâmetros ou fluxos — é mudar o propósito ou o paradigma do sistema. A maioria das políticas públicas actua nos pontos de menor alavancagem."),
    (216, 4, "SISTEMAS_E_COMPLEXIDADE", "🧵 FIO: Butterfly effect, mercados adaptativos, leverage points. O que é que os três revelam sobre onde intervir num sistema que queres mudar?"),

    (217, 1, "SISTEMAS_E_COMPLEXIDADE", "A 'emergência' em sistemas complexos: propriedades que não existem nos componentes individuais aparecem ao nível do sistema. A consciência não está em nenhum neurónio; a liquidez não está em nenhuma molécula de água; a inteligência de uma colmeia não está em nenhuma abelha. O todo não é a soma das partes — é qualitativamente diferente."),
    (217, 2, "SISTEMAS_E_COMPLEXIDADE", "Os estudos de 'tipping points' de Malcolm Gladwell — popularizados mas baseados em investigação real de sistemas — mostram que mudanças sociais muitas vezes não são lineares: nada muda durante muito tempo e depois tudo muda de repente. A ausência de mudança visível não implica ausência de pressão que se acumula."),
    (217, 3, "SISTEMAS_E_COMPLEXIDADE", "O princípio de Peter: numa hierarquia, as pessoas são promovidas até atingirem o nível da sua própria incompetência. O resultado é que todas as posições são eventualmente ocupadas por pessoas que são incompetentes para elas. Não é sátira — é um modelo descritivo de como as organizações acumulam mediocridade no topo."),
    (217, 4, "SISTEMAS_E_COMPLEXIDADE", "🧵 FIO: Emergência, tipping points, princípio de Peter. O que é que os três revelam sobre o comportamento de sistemas que ninguém controla completamente?"),

    (218, 1, "SISTEMAS_E_COMPLEXIDADE", "A 'law of unintended consequences': intervenções em sistemas complexos produzem regularmente consequências que não foram previstas e que frequentemente são piores do que o problema original. A proibição do álcool nos EUA criou o crime organizado moderno. O DDT que salvou milhões de vidas quase destruiu as aves de rapina. Cada solução é o início de um novo problema."),
    (218, 2, "SISTEMAS_E_COMPLEXIDADE", "O 'cobra effect': o governo colonial britânico na Índia ofereceu recompensa por cobras mortas para reduzir a população. Os indianos começaram a criar cobras para as matar e cobrar. Quando o programa foi cancelado, as cobras criadas foram libertadas — a população de cobras aumentou. O incentivo que parecia alinhar interesses criou comportamento que subverteu o objectivo."),
    (218, 3, "SISTEMAS_E_COMPLEXIDADE", "A 'goodhart's law': quando uma medida se torna um objectivo, deixa de ser uma boa medida. Os hospitais que são avaliados por taxa de mortalidade transferem os doentes mais graves antes de morrerem. As escolas que são avaliadas por resultados em testes ensinam para os testes. Toda a métrica que cria incentivos é eventualmente corrompida pelos incentivos que cria."),
    (218, 4, "SISTEMAS_E_COMPLEXIDADE", "🧵 FIO: Unintended consequences, cobra effect, Goodhart's law. O que é que os três revelam sobre o que acontece quando tentamos controlar sistemas que são mais complexos do que o nosso modelo deles?"),

    (219, 1, "SISTEMAS_E_COMPLEXIDADE", "O 'feedback loop' positivo e negativo: loops negativos corrigem desvios e mantêm estabilidade (termóstato, temperatura corporal); loops positivos amplificam desvios e produzem crescimento ou colapso (população, inflação, viral spreading). A maioria dos sistemas saudáveis tem ambos. A instabilidade vem de loops positivos sem loops negativos compensatórios."),
    (219, 2, "SISTEMAS_E_COMPLEXIDADE", "O 'resilience' de sistemas: os ecossistemas mais resilientes são os mais diversos — têm múltiplas espécies capazes de desempenhar funções similares, pelo que a perda de uma não colapsa o sistema. A monocultura — no agronegócio, na economia, na política, no pensamento — é eficiente a curto prazo e catastroficamente frágil a longo prazo."),
    (219, 3, "SISTEMAS_E_COMPLEXIDADE", "O 'stockdale paradox' como princípio de sistema: Jim Collins identificou que os líderes que levaram empresas de bom a óptimo confrontavam os factos mais duros da realidade actual enquanto mantinham confiança inabalável no resultado final. Optimismo sobre o fim; realismo brutal sobre o presente. O sistema que nega o presente colapsa; o que nega o futuro estagna."),
    (219, 4, "SISTEMAS_E_COMPLEXIDADE", "🧵 FIO: Feedback loops, resiliência e diversidade, Stockdale paradox. O que é que os três revelam sobre o que mantém um sistema — ou uma pessoa — funcional sob pressão?"),

    (220, 1, "SISTEMAS_E_COMPLEXIDADE", "A 'network effect': o valor de uma rede cresce exponencialmente com o número de utilizadores — metcalfe's law. O telefone não valia nada com um utilizador; torna-se indispensável quando todos o têm. O mesmo padrão explica monopólios de plataforma: uma vez que uma rede tem massa crítica, compete contra si própria, não contra alternativas."),
    (220, 2, "SISTEMAS_E_COMPLEXIDADE", "Os estudos de 'contagion' social — de Nicholas Christakis — mostram que comportamentos, emoções e até peso corporal se propagam em redes sociais até três graus de separação: os amigos dos amigos dos teus amigos influenciam quem és. Não é metáfora; é transmissão social mensurável. O teu ambiente social altera a tua biologia."),
    (220, 3, "SISTEMAS_E_COMPLEXIDADE", "O 'lindy effect' de Nassim Taleb: a longevidade esperada de algo não-perecível é proporcional à sua idade actual. Um livro publicado há 100 anos provavelmente durará mais 100; um publicado há um mês provavelmente não durará um ano. O que sobreviveu ao tempo demonstrou robustez que o novo ainda não provou. O velho não é obsoleto; é testado."),
    (220, 4, "SISTEMAS_E_COMPLEXIDADE", "🧵 FIO: Network effect, contagion social, Lindy effect. O que é que os três revelam sobre como os sistemas crescem, se propagam e persistem?"),

    (221, 1, "SISTEMAS_E_COMPLEXIDADE", "A 'normal accident theory' de Charles Perrow: em sistemas complexos e fortemente acoplados — centrais nucleares, aviões, mercados financeiros — acidentes são normais e inevitáveis. Não porque as pessoas sejam negligentes, mas porque a densidade de interacções torna impossível antecipar todas as combinações possíveis de falhas. A perfeição humana não previne acidentes sistémicos."),
    (221, 2, "SISTEMAS_E_COMPLEXIDADE", "O 'minimum viable product' em startup culture não é apenas sobre velocidade — é sobre sistemas de feedback. Lançar cedo e iterar baseado em resposta real é epistemologicamente superior a planear longamente baseado em suposições. O mercado como sistema de produção de informação que nenhuma análise interna substitui."),
    (221, 3, "SISTEMAS_E_COMPLEXIDADE", "A 'theory of constraints' de Eliyahu Goldratt: qualquer sistema tem exactamente uma restrição que limita o seu desempenho global. Melhorar qualquer outra parte do sistema não aumenta o output total. Toda a optimização deve focar a restrição — identificá-la, explorar a sua capacidade actual, e só depois elevar o limite. Onde está o teu bottleneck real?"),
    (221, 4, "SISTEMAS_E_COMPLEXIDADE", "🧵 FIO: Normal accidents, MVP, theory of constraints. O que é que os três revelam sobre como melhorar sistemas reais em vez de sistemas ideais?"),

    (222, 1, "SISTEMAS_E_COMPLEXIDADE", "O 'black swan' de Taleb: os eventos raros e de alto impacto — que são imprevisíveis pela sua natureza — moldam a história mais do que os eventos previsíveis e frequentes. A maioria dos modelos de risco usa o passado para prever o futuro e falha sistematicamente nos eventos que mais importam. O planeamento para o normal deixa-te exposto ao excepcional."),
    (222, 2, "SISTEMAS_E_COMPLEXIDADE", "Os fungos micorrízicos formam redes subterrâneas que conectam árvores diferentes, transferindo nutrientes e sinais químicos de alerta entre elas. Árvores em stress recebem recursos de árvores vizinhas saudáveis. O que parece uma floresta de indivíduos é um superorganismo cooperativo. A competição visível coexiste com a cooperação invisível."),
    (222, 3, "SISTEMAS_E_COMPLEXIDADE", "O 'punctuated equilibrium' de Gould e Eldredge: a evolução não é gradual e contínua — é períodos longos de estabilidade interrompidos por mudanças rápidas. O mesmo padrão aparece em história, tecnologia, mercados, e vidas individuais. Longos períodos de aparente estagnação são frequentemente preparação para transformação abrupta."),
    (222, 4, "SISTEMAS_E_COMPLEXIDADE", "🧵 FIO: Black swan, fungos micorrízicos, punctuated equilibrium. O que é que os três revelam sobre as forças invisíveis que determinam quando sistemas mudam?"),

    (223, 1, "SISTEMAS_E_COMPLEXIDADE", "A 'autopoiesis' de Maturana e Varela: os sistemas vivos são auto-produtores — criam e mantêm a si próprios continuamente. O que define um ser vivo não é a sua composição mas o processo de se manter como processo. A identidade de um organismo é o padrão que persiste, não a matéria que o constitui. Uma pessoa é um processo, não uma substância."),
    (223, 2, "SISTEMAS_E_COMPLEXIDADE", "O 'iron law of oligarchy' de Robert Michels: em qualquer organização, independentemente de quão democrática na origem, o poder tende a concentrar-se numa minoria que o perpetua. Não por corrupção — por necessidade funcional de coordenação e especialização. A democracia organizacional é instável por natureza; a oligarquia é o seu estado de equilíbrio."),
    (223, 3, "SISTEMAS_E_COMPLEXIDADE", "A 'complexity theory' aplicada à vida: os sistemas que se mantêm na 'edge of chaos' — nem demasiado ordenados (rígidos, incapazes de adaptação) nem demasiado caóticos (sem padrão, sem coerência) — são os que exibem comportamento mais rico e adaptativo. A vida é um fenómeno de fronteira entre a ordem e o caos."),
    (223, 4, "SISTEMAS_E_COMPLEXIDADE", "🧵 FIO: Autopoiesis, iron law of oligarchy, edge of chaos. O que é que os três revelam sobre os sistemas que se mantêm vivos e adaptáveis?"),

    (224, 1, "SISTEMAS_E_COMPLEXIDADE", "O 'scale-free network' — redes onde alguns nós têm exponencialmente mais conexões que outros — descreve a internet, as redes sociais, as redes de citação científica, as redes de transporte. Em todas, os hubs mais conectados são mais resistentes a falhas aleatórias mas radicalmente vulneráveis a ataques dirigidos. A força concentrada é fraqueza distribuída."),
    (224, 2, "SISTEMAS_E_COMPLEXIDADE", "A 'diffusion of innovations' de Everett Rogers: novas ideias e tecnologias propagam-se em padrão em S — lentamente no início (inovadores, early adopters), acelerando no meio (maioria), e desacelerando no fim (laggards). O timing de adopção determina vantagens e riscos radicalmente diferentes. Ser primeiro não é sempre ser melhor."),
    (224, 3, "SISTEMAS_E_COMPLEXIDADE", "O 'observer effect' em ciências sociais — o mero acto de estudar um grupo social altera o comportamento do grupo. Os trabalhadores do estudo de Hawthorne aumentaram a produtividade simplesmente por serem observados, independentemente das condições de trabalho alteradas. Em sistemas humanos, o modelo interfere sempre com o fenómeno que descreve."),
    (224, 4, "SISTEMAS_E_COMPLEXIDADE", "🧵 FIO: Scale-free networks, difusão de inovações, efeito Hawthorne. O que é que os três revelam sobre como a estrutura de um sistema determina o que pode acontecer nele?"),

    (225, 1, "SISTEMAS_E_COMPLEXIDADE", "A 'stigmergy' nas colmeias de abelhas e formigas: sem comunicação centralizada, organismos simples criam estruturas de extraordinária complexidade através de sinais deixados no ambiente. Cada acção cria condições para a próxima acção de outros. A coordenação sem coordenador. O resultado inteligente sem mente central."),
    (225, 2, "SISTEMAS_E_COMPLEXIDADE", "O 'Red Queen effect' na biologia evolutiva: espécies predador-presa co-evoluem numa corrida armamentista perpétua onde é necessário correr constantemente para ficar no mesmo lugar. Aplicado a mercados, competição, e vida pessoal: a manutenção de posição requer evolução contínua. Estar parado é retroceder num sistema em movimento."),
    (225, 3, "SISTEMAS_E_COMPLEXIDADE", "A 'Jevons paradox': aumentar a eficiência de uso de um recurso frequentemente aumenta o consumo total desse recurso, porque a eficiência torna-o mais barato e acessível. Carros mais eficientes levaram a mais quilómetros percorridos. Iluminação mais eficiente levou a mais iluminação. A solução técnica resolve o problema individual e amplifica o problema sistémico."),
    (225, 4, "SISTEMAS_E_COMPLEXIDADE", "🧵 FIO: Stigmergy, Red Queen, Jevons paradox. O que é que os três revelam sobre os sistemas que se adaptam mais rápido do que as nossas soluções?"),

    (226, 1, "SISTEMAS_E_COMPLEXIDADE", "O 'cargo cult' — tribos do Pacífico que imitavam rituais de controlo do tráfego aéreo com bambú esperando que aviões carregados de bens chegassem — é uma metáfora para todas as imitações de superfície sem compreensão de mecanismo. Richard Feynman usou o termo para criticar ciências sociais que imitam a forma da ciência sem o método. Forma sem função."),
    (226, 2, "SISTEMAS_E_COMPLEXIDADE", "A 'cybernetics' de Norbert Wiener — o estudo do controlo e comunicação em sistemas — estabeleceu que toda a acção inteligente requer feedback. Sem informação sobre o efeito das tuas acções, não podes corrigir o curso. O sistema que não tem mecanismo de feedback aprende nada e muda nada. A resistência ao feedback é resistência ao crescimento."),
    (226, 3, "SISTEMAS_E_COMPLEXIDADE", "O 'complex adaptive system' não tem um plano central — adapta-se através de regras locais simples que produzem comportamento global complexo. Os mercados, as cidades, as línguas, os sistemas imunes — todos são CAS. A tentação de gerir CAS com controlo centralizado sistematicamente produz resultados piores do que deixar as regras locais funcionarem."),
    (226, 4, "SISTEMAS_E_COMPLEXIDADE", "🧵 FIO: Cargo cult, cibernética, complex adaptive systems. O que é que os três revelam sobre a diferença entre controlar um sistema e compreender como funciona?"),

    (227, 1, "SISTEMAS_E_COMPLEXIDADE", "O 'fat tail distribution' — distribuições onde eventos extremos são muito mais frequentes do que uma distribuição normal prevê — descreve melhor os mercados financeiros, os desastres naturais, e as guerras do que a curva de sino. Planear apenas para eventos de 2-sigma deixa-te exposto aos de 5-sigma que na realidade ocorrem com muito mais frequência do que o modelo prevê."),
    (227, 2, "SISTEMAS_E_COMPLEXIDADE", "O 'monocultura cognitiva' — quando todos numa organização foram formados da mesma forma, leram os mesmos livros, e partilham os mesmos pressupostos — cria uma cegueira colectiva para os riscos e oportunidades que estão fora do modelo partilhado. A diversidade de pensamento não é conforto; é seguro cognitivo contra os pontos cegos do grupo."),
    (227, 3, "SISTEMAS_E_COMPLEXIDADE", "A 'requisite variety' de Ashby: para um sistema de controlo ser eficaz, tem de ter pelo menos tanta variedade de respostas quanto o sistema que controla tem de perturbações possíveis. Uma organização só consegue responder a desafios que o seu repertório de respostas contém. Quem tem mais modelos mentais tem mais opções de resposta."),
    (227, 4, "SISTEMAS_E_COMPLEXIDADE", "🧵 FIO: Fat tails, monocultura cognitiva, requisite variety. O que é que os três revelam sobre o que torna uma mente — ou organização — resiliente ao inesperado?"),

    (228, 1, "SISTEMAS_E_COMPLEXIDADE", "O 'lock-in' tecnológico — a persistência de tecnologias inferiores por causa dos custos de transição — explica o teclado QWERTY, o VHS, o Windows, o carvão. Uma vez que um sistema tem utilizadores suficientes, mudar torna-se mais caro do que manter o inferior. O passado determina o presente mesmo quando o presente seria melhor diferente."),
    (228, 2, "SISTEMAS_E_COMPLEXIDADE", "A 'path dependency' em história: os eventos iniciais de um processo constrangem as opções futuras de forma que o caminho tomado é mais determinante do que as condições actuais. A Constituição Americana foi escrita para um país de 4 milhões de pessoas; governa 335 milhões porque os custos de mudança são maiores do que os custos de adaptação."),
    (228, 3, "SISTEMAS_E_COMPLEXIDADE", "O 'creative destruction' em sistemas: Schumpeter argumentou que o capitalismo só se mantém produtivo destruindo continuamente as suas estruturas existentes para permitir novas. Os sistemas que protegem excessivamente o existente perdem a capacidade de inovar. A destruição criativa é violenta para os que perdem e necessária para o sistema."),
    (228, 4, "SISTEMAS_E_COMPLEXIDADE", "🧵 FIO: Lock-in, path dependency, creative destruction. O que é que os três revelam sobre como o passado constrange o futuro e como se escapa?"),

    (229, 1, "SISTEMAS_E_COMPLEXIDADE", "O 'collateral damage' na complexidade: em sistemas densamente interligados, qualquer intervenção tem efeitos em partes do sistema que não eram o alvo. A antibioterapia mata bactérias patogénicas e microbioma intestinal saudável. A intervenção cirúrgica tem exactidão clínica e incerteza sistémica. Não há intervenção em sistema complexo que não tenha custos não-alvo."),
    (229, 2, "SISTEMAS_E_COMPLEXIDADE", "A 'sensemaking' de Karl Weick: em situações de alta complexidade e ambiguidade, as pessoas constroem retrospectivamente o sentido do que aconteceu — interpretam o passado para criar a narrativa de acção futura. Em crises, o que as organizações fazem não é executar planos; é criar sentido suficiente para agir. A acção precede o sentido, não o contrário."),
    (229, 3, "SISTEMAS_E_COMPLEXIDADE", "O 'cynefin framework' de Dave Snowden: categoriza problemas em quatro domínios — simples (relação causa-efeito óbvia), complicado (requer expertise), complexo (causal retrospectivamente claro mas não prospectivamente), caótico (sem relação causal visível). A maioria dos problemas humanos sérios é complexa, não complicada — e tratá-los como complicados é a fonte de muitas catástrofes de gestão."),
    (229, 4, "SISTEMAS_E_COMPLEXIDADE", "🧵 FIO: Collateral damage, sensemaking, Cynefin. O que é que os três revelam sobre a diferença entre resolver problemas complicados e navegar problemas complexos?"),

    (230, 1, "SISTEMAS_E_COMPLEXIDADE", "O 'tragedy of the horizon' na política climática: os políticos tomam decisões com horizonte de 4-5 anos; os efeitos climáticos têm horizonte de décadas. O sistema político está estruturalmente incapaz de resolver problemas cujos custos e benefícios estão além do ciclo eleitoral. A tragédia não é moral; é arquitectural."),
    (230, 2, "SISTEMAS_E_COMPLEXIDADE", "Os 'sistemas imunitários' como modelo de segurança: os mais eficazes não são os mais fortes — são os que discriminam melhor entre self e non-self, entre ameaça real e falso positivo. Um sistema imunitário hiperactivado ataca o próprio corpo (auto-imune). Um sistema de segurança hiper-reactivo ataca a liberdade que deveria proteger. A calibração é mais valiosa do que a força."),
    (230, 3, "SISTEMAS_E_COMPLEXIDADE", "O 'cargo ship problem': os navios de carga modernos são demasiado grandes para mudar de direcção rapidamente. A eficiência de escala criou incapacidade de adaptação rápida. Organizações, países, e pessoas que optimizaram para eficiência em condições estáveis são as mais vulneráveis quando as condições mudam abruptamente. A optimização e a adaptabilidade são em tensão."),
    (230, 4, "SISTEMAS_E_COMPLEXIDADE", "🧵 FIO: Tragedy of the horizon, sistema imunitário, cargo ship. O que é que os três revelam sobre os trade-offs entre eficiência e adaptabilidade em sistemas reais?"),

    (231, 1, "SISTEMAS_E_COMPLEXIDADE", "O 'zero-sum vs positive-sum' thinking: em jogos de soma zero, o ganho de um é a perda do outro; em jogos de soma positiva, cooperação cria valor que não existia. A maior parte das relações humanas produtivas são de soma positiva mas são habitadas com psicologia de soma zero. A riqueza total do mundo cresceu 100x nos últimos 200 anos — não foi redistribuída a partir de nenhuma fonte fixa."),
    (231, 2, "SISTEMAS_E_COMPLEXIDADE", "O 'double bind' de Gregory Bateson: uma situação comunicativa em que receber mensagens contraditórias de uma figura de autoridade — e não comentar a contradição — cria paralisia cognitiva. Bateson estudou-o como factor em esquizofrenia familiar. Generalizando: sistemas que criam expectativas contraditórias sem mecanismo de metacomunicação são patogénicos."),
    (231, 3, "SISTEMAS_E_COMPLEXIDADE", "O 'anti-fragility' de Taleb: onde os sistemas frágeis se deterioram com stress e os robustos o absorvem, os anti-frágeis melhoram com ele. Os músculos são anti-frágeis: ficam mais fortes com o stress que os danifica. O sistema imunitário, a aprendizagem, a escrita criativa — todos melhoram com exposição ao stress controlado. O oposto do frágil não é o robusto; é o anti-frágil."),
    (231, 4, "SISTEMAS_E_COMPLEXIDADE", "🧵 FIO: Zero-sum vs positive-sum, double bind, anti-fragility. O que é que os três revelam sobre como podes construir sistemas pessoais que melhorem com o stress?"),

    (232, 1, "SISTEMAS_E_COMPLEXIDADE", "O 'information cascade': quando as pessoas tomam decisões sequencialmente e cada uma observa as decisões anteriores sem ter acesso à informação privada dos outros, podem todos seguir uma escolha errada — não por irracionalidade, mas porque a informação pública (o que todos fizeram) sobrepõe a informação privada (o que cada um sabe). A sabedoria das multidões pode ser uma cascata de erros em série."),
    (232, 2, "SISTEMAS_E_COMPLEXIDADE", "O 'Minsky moment' em mercados financeiros: a estabilidade prolongada gera complacência que gera instabilidade. Períodos longos sem crises levam os actores a assumir mais risco, o que acumula fragilidade sistémica que eventualmente colapsa. A calmaria não é sinal de segurança; pode ser sinal de acumulação de risco invisível."),
    (232, 3, "SISTEMAS_E_COMPLEXIDADE", "O 'OODA loop' de John Boyd — Observe, Orient, Decide, Act — como modelo de tomada de decisão em ambiente de alta incerteza. A vantagem competitiva vem de ciclar mais rápido que o adversário — não apenas agir mais rápido, mas orientar mais rápido. A capacidade de actualizar o modelo mental mais rapidamente do que o ambiente muda é a competência central."),
    (232, 4, "SISTEMAS_E_COMPLEXIDADE", "🧵 FIO: Information cascade, Minsky moment, OODA loop. O que é que os três revelam sobre como tomar decisões em sistemas que mudam mais rápido do que os consegues compreender?"),

    (233, 1, "SISTEMAS_E_COMPLEXIDADE", "A 'homeostasis' biológica — a manutenção de condições internas estáveis num ambiente externo variável — requer sistemas de feedback precisos e redundantes. A temperatura corporal, o pH sanguíneo, o açúcar no sangue são mantidos dentro de margens estreitas por múltiplos mecanismos independentes. A robustez biológica vem da redundância, não da eficiência."),
    (233, 2, "SISTEMAS_E_COMPLEXIDADE", "O 'wicked problem' de Rittel e Webber: problemas para os quais não existe formulação definitiva do problema, não existe teste único de solução, e cada tentativa de solução altera o problema. Pobreza, sustentabilidade, saúde mental pública — são wicked problems. Tratá-los como tame problems — com soluções definitivas — produz consistentemente fracasso."),
    (233, 3, "SISTEMAS_E_COMPLEXIDADE", "O 'adjacent possible' aplicado a sistemas: em qualquer momento, o conjunto de estados possíveis de um sistema é determinado pelo seu estado actual. O futuro imediato é sempre mais estreito do que o futuro distante — mas o futuro distante é construído através do futuro imediato. Não podes saltar para qualquer futuro; podes saltar para os possíveis adjacentes."),
    (233, 4, "SISTEMAS_E_COMPLEXIDADE", "🧵 FIO: Homeostasia, wicked problems, adjacent possible. O que é que os três revelam sobre como sistemas complexos se mantêm, falham e evoluem?"),

    (234, 1, "SISTEMAS_E_COMPLEXIDADE", "A 'modularity' em design de sistemas: sistemas divididos em módulos com interfaces bem definidas e dependências internas são mais resilientes, mais fáceis de modificar, e mais capazes de evoluir do que sistemas monolíticos. O mesmo princípio aplica-se a identidade, a conhecimento, e a estratégia de vida — compartimentação inteligente permite falha local sem colapso global."),
    (234, 2, "SISTEMAS_E_COMPLEXIDADE", "O 'Matthew effect' nos sistemas de reputação: 'aos que têm, dar-se-á mais.' Cientistas com mais citações recebem mais citações; empreendedores com um exit recebem mais funding; autores publicados recebem mais contratos. A vantagem acumulativa torna o sucesso inicial mais determinante do que a qualidade marginal. Entrar cedo num sistema em crescimento é frequentemente mais importante do que ser o melhor."),
    (234, 3, "SISTEMAS_E_COMPLEXIDADE", "O 'dead cat bounce' nos mercados — uma recuperação temporária em queda prolongada — é um aviso contra confundir sinais locais com tendências sistémicas. Padrões de curto prazo em sistemas complexos são frequentemente ruído; as tendências de longo prazo são sinal. A dificuldade é que no curto prazo o ruído e o sinal são indistinguíveis sem contexto histórico."),
    (234, 4, "SISTEMAS_E_COMPLEXIDADE", "🧵 FIO: Modularity, Matthew effect, dead cat bounce. O que é que os três revelam sobre como se posicionas dentro de sistemas para crescer com eles?"),

    (235, 1, "SISTEMAS_E_COMPLEXIDADE", "O 'exploration vs exploitation' dilemma em sistemas adaptativos: um sistema que só explora o que sabe optimiza para o presente e fica cego às mudanças de ambiente; um que só explora perde eficiência atual por descoberta futura. Os sistemas mais robustos alternam dinamicamente entre os dois modos. A questão não é escolher — é quando fazer cada um."),
    (235, 2, "SISTEMAS_E_COMPLEXIDADE", "O 'robustness-efficiency tradeoff': sistemas optimizados para eficiência têm pouca slack — recursos não utilizados, redundâncias, capacidade excedente. Mas é exactamente essa slack que permite absorver choques. A crise financeira de 2008 foi em parte causada por sistemas financeiros tão optimizados para eficiência que não tinham buffer para absorver falhas locais."),
    (235, 3, "SISTEMAS_E_COMPLEXIDADE", "A 'evolutionary stable strategy' (ESS) em biologia evolutiva: uma estratégia que, uma vez adoptada pela maioria de uma população, não pode ser invadida por nenhuma estratégia alternativa. O equilíbrio não é o melhor resultado possível — é o resultado estável dada a distribuição de estratégias dos outros. O equilíbrio e o óptimo raramente coincidem."),
    (235, 4, "SISTEMAS_E_COMPLEXIDADE", "🧵 FIO: Exploration vs exploitation, robustness-efficiency, ESS. O que é que os três revelam sobre como equilibrar estabilidade e crescimento num sistema que muda?"),

    (236, 1, "SISTEMAS_E_COMPLEXIDADE", "O 'second-order thinking' de Howard Marks: pensar não apenas no efeito directo de uma acção mas no efeito do efeito. Se investes numa oportunidade óbvia, o teu concorrente também o faz — o que acontece ao retorno? Se toda a gente adopta a mesma estratégia de produtividade, que vantagem dá? O pensamento de segunda ordem é raro e portanto mais valioso."),
    (236, 2, "SISTEMAS_E_COMPLEXIDADE", "O 'narrative fallacy' de Taleb: o cérebro constrói narrativas causais para sequências de eventos aleatórios. Depois de um evento, a sua causa parece óbvia; antes do evento, era imprevisível. O 'hindsight bias' faz tudo parecer inevitável em retrospectiva. A história que contamos sobre o passado é ficção causal imposta sobre contingência real."),
    (236, 3, "SISTEMAS_E_COMPLEXIDADE", "O 'diffusion of responsibility' em sistemas: quanto maior o grupo responsável por uma decisão, menor a responsabilidade individual sentida — e portanto piores as decisões tomadas. O 'bystander effect' é o mesmo fenómeno: com mais testemunhas de uma emergência, menos probabilidade de qualquer uma agir. A responsabilidade partilhada diluída pode ser responsabilidade nula."),
    (236, 4, "SISTEMAS_E_COMPLEXIDADE", "🧵 FIO: Second-order thinking, narrative fallacy, diffusion of responsibility. O que é que os três revelam sobre os erros sistemáticos que cometes ao analisar sistemas?"),

    (237, 1, "SISTEMAS_E_COMPLEXIDADE", "O 'game theory' e a cooperação: Robert Axelrod mostrou através de torneios de iterated prisoner's dilemma que a estratégia 'tit for tat' — coopera na primeira jogada, depois faz o que o outro fez — é robustamente superior a qualquer estratégia mais sofisticada. A cooperação condicional, directa, e com memória é a base evolutiva da moralidade social."),
    (237, 2, "SISTEMAS_E_COMPLEXIDADE", "O 'catastrophe theory' de René Thom: sistemas que mudam suavemente em resposta a inputs suaves podem, num determinado limiar, colapsar ou transformar-se abruptamente. A folha que dobra e não dobra — pequenas mudanças na força não mudam nada até um ponto crítico onde tudo muda de uma vez. O limiar de colapso é invisível antes de ser cruzado."),
    (237, 3, "SISTEMAS_E_COMPLEXIDADE", "O 'institutional isomorphism' de DiMaggio e Powell: organizações num mesmo campo tendem a tornar-se similares umas às outras — não por eficiência mas por pressão de legitimidade. As empresas adoptam as mesmas práticas de gestão, as universidades os mesmos rankings, os hospitais os mesmos protocolos — não porque sejam as melhores, mas porque é o que se faz. A pressão de conformidade sistémica é mais forte do que a lógica interna."),
    (237, 4, "SISTEMAS_E_COMPLEXIDADE", "🧵 FIO: Tit for tat, catastrophe theory, isomorphismo institucional. O que é que os três revelam sobre como sistemas humanos evoluem para cooperação e conformidade?"),

    (238, 1, "SISTEMAS_E_COMPLEXIDADE", "O 'overfitting' em machine learning — quando um modelo aprende os dados de treino tão bem que falha em generalizar para dados novos — é uma metáfora para a armadilha cognitiva de optimizar para o passado específico em vez de para princípios generalizáveis. Um currículo demasiado especializado, uma estratégia demasiado adaptada ao mercado actual, uma personalidade demasiado calibrada para um contexto — todos são overfitting."),
    (238, 2, "SISTEMAS_E_COMPLEXIDADE", "O 'dark matter' da democracia — as instituições informais, normas não escritas, e expectativas tácitas que mantêm os sistemas democráticos a funcionar além das regras formais — só se torna visível quando desaparece. A democracia precisa de ser habitada com boa fé pelos seus actores; as regras formais não conseguem substituir o que a cultura política informal garante."),
    (238, 3, "SISTEMAS_E_COMPLEXIDADE", "O físico Murray Gell-Mann cunhou o 'plectics' — o estudo da simplicidade e da complexidade. A questão central: como é que regras simples produzem comportamentos complexos? E como é que comportamentos complexos revelam regras simples subjacentes? A vida inteira é uma oscilação entre estes dois movimentos: encontrar o padrão simples no complexo, e ver a complexidade no aparentemente simples."),
    (238, 4, "SISTEMAS_E_COMPLEXIDADE", "🧵 FIO: Overfitting, dark matter democrático, Gell-Mann plectics. O que é que os três revelam sobre a relação entre simplicidade e complexidade no mundo que habitas?"),
]

# =============================================================================
# MÓDULO — Motor de entrega
# =============================================================================

class BallKnowledgeModule:
    """
    Motor de entrega do Fio de Ariadne.

    Uso:
        module = BallKnowledgeModule()
        text = module.get_next_drop()       # retorna o próximo drop
        module.mark_delivered(drop_id)      # marca como entregue
    """

    def __init__(self, db_path: str = str(DB_PATH)):
        self.db_path = db_path
        self._init_db()

    # ------------------------------------------------------------------
    # SETUP
    # ------------------------------------------------------------------

    def _init_db(self):
        os.makedirs(os.path.dirname(self.db_path) or ".", exist_ok=True)
        with get_db_client() as conn:
            try:
                conn.row_factory = sqlite3.Row
            except Exception:
                pass
            conn.execute("""
                CREATE TABLE IF NOT EXISTS threads (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    thread_id   INTEGER NOT NULL,
                    position    INTEGER NOT NULL,
                    category    TEXT    NOT NULL,
                    content     TEXT    NOT NULL,
                    delivered   INTEGER DEFAULT 0,
                    delivered_at TEXT
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS delivery_state (
                    key     TEXT PRIMARY KEY,
                    value   TEXT
                )
            """)
            conn.commit()

    def seed(self):
        """Popula a base de dados com todos os drops. Idempotente."""
        with get_db_client() as conn:
            try:
                conn.row_factory = sqlite3.Row
            except Exception:
                pass
            existing = conn.execute(
                "SELECT COUNT(*) FROM threads"
            ).fetchone()[0]
            if existing > 0:
                logger.info("[BallKnowledge] Base de dados já contém %d drops. Seed ignorado.", existing)
                return

            conn.executemany(
                "INSERT INTO threads (thread_id, position, category, content) VALUES (?,?,?,?)",
                THREADS
            )
            conn.commit()
            logger.info("[BallKnowledge] Seed completo: %d drops inseridos.", len(THREADS))

    def _normalize_drop_row(self, row) -> Optional[dict]:
        if not row:
            return None
        if isinstance(row, dict):
            return row
        if hasattr(row, "keys"):
            return dict(row)
        if isinstance(row, (tuple, list)) and len(row) >= 5:
            return {
                "id": row[0],
                "thread_id": row[1],
                "position": row[2],
                "category": row[3],
                "content": row[4],
            }
        return None

    # ------------------------------------------------------------------
    # ENTREGA
    # ------------------------------------------------------------------

    def get_next_drop(self) -> Optional[str]:
        """
        Retorna o próximo drop a entregar, seguindo a ordem das threads.
        Dentro de cada thread, respeita a sequência de posições (1→2→3→4).
        Só avança para a thread seguinte quando a anterior estiver completa.
        Retorna None quando todos os drops foram entregues.
        """
        with get_db_client() as conn:
            try:
                conn.row_factory = sqlite3.Row
            except Exception:
                pass

            # Encontrar o próximo drop não entregue na thread mais baixa activa
            row = conn.execute("""
                SELECT id, thread_id, position, category, content
                FROM threads
                WHERE delivered = 0
                ORDER BY thread_id ASC, position ASC
                LIMIT 1
            """).fetchone()
            drop = self._normalize_drop_row(row)

            if not drop:
                return None

            # Verificar se todos os drops anteriores desta thread foram entregues
            # (garante que não saltamos posições dentro de uma thread)
            if drop["position"] > 1:
                missing_before = conn.execute("""
                    SELECT COUNT(*) FROM threads
                    WHERE thread_id = ? AND position < ? AND delivered = 0
                """, (drop["thread_id"], drop["position"])).fetchone()[0]

                if missing_before > 0:
                    # Algo está fora de ordem — retorna o primeiro não entregue da thread
                    row = conn.execute("""
                        SELECT id, thread_id, position, category, content
                        FROM threads
                        WHERE thread_id = ? AND delivered = 0
                        ORDER BY position ASC
                        LIMIT 1
                    """, (drop["thread_id"],)).fetchone()
                    drop = self._normalize_drop_row(row)

            return drop

    def mark_delivered(self, drop_id: int):
        """Marca um drop como entregue."""
        with get_db_client() as conn:
            try:
                conn.row_factory = sqlite3.Row
            except Exception:
                pass
            conn.execute(
                "UPDATE threads SET delivered = 1, delivered_at = ? WHERE id = ?",
                (datetime.now().isoformat(), drop_id)
            )
            conn.commit()

    def deliver_next(self) -> Optional[str]:
        """
        Obtém o próximo drop, formata-o para envio e marca-o como entregue.
        Retorna a string formatada ou None se não houver drops pendentes.
        """
        drop = self.get_next_drop()
        if not drop:
            logger.info("[BallKnowledge] Todos os drops foram entregues.")
            return None

        self.mark_delivered(drop["id"])

        # Formatar mensagem
        is_fio = drop["position"] == 4
        prefix = "🧵" if is_fio else "💡"

        msg_lines = [
            f"{prefix} *BALL KNOWLEDGE*",
            f"_Thread #{drop['thread_id']} · {drop['category'].replace('_', ' ').title()}_",
            "",
            drop["content"],
        ]
        return "\n".join(msg_lines)

    def stats(self) -> dict:
        """Estatísticas do estado de entrega."""
        with get_db_client() as conn:
            try:
                conn.row_factory = sqlite3.Row
            except Exception:
                pass
            total = conn.execute("SELECT COUNT(*) FROM threads").fetchone()[0]
            delivered = conn.execute(
                "SELECT COUNT(*) FROM threads WHERE delivered = 1"
            ).fetchone()[0]
            threads_complete = conn.execute("""
                SELECT COUNT(DISTINCT thread_id) FROM threads
                WHERE thread_id NOT IN (
                    SELECT DISTINCT thread_id FROM threads WHERE delivered = 0
                )
            """).fetchone()[0]

        return {
            "total_drops": total,
            "delivered": delivered,
            "pending": total - delivered,
            "threads_complete": threads_complete,
            "progress_pct": round((delivered / total * 100) if total else 0, 1),
        }


class AriadneEngine(BallKnowledgeModule):
    """
    Alias de compatibilidade para o pipeline de cron.
    Mantem a API de BallKnowledgeModule (get_next_drop/mark_delivered).
    """



# =============================================================================
# CLI — python ball_knowledge.py --seed / --stats / --next
# =============================================================================

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")

    parser = argparse.ArgumentParser(description="Ball Knowledge CLI")
    parser.add_argument("--seed",  action="store_true", help="Popula a base de dados")
    parser.add_argument("--stats", action="store_true", help="Mostra estatísticas")
    parser.add_argument("--next",  action="store_true", help="Mostra o próximo drop (sem marcar)")
    parser.add_argument("--deliver", action="store_true", help="Entrega e marca o próximo drop")
    args = parser.parse_args()

    module = BallKnowledgeModule()

    if args.seed:
        source_name = get_db_source_name()
        print(f"[SEED] A injetar dados em: {source_name}")
        module.seed()
        s = module.stats()
        print(f"Seed completo: {s['total_drops']} drops em base de dados.")

    if args.stats:
        s = module.stats()
        print(f"📊 Drops total:       {s['total_drops']}")
        print(f"   Entregues:         {s['delivered']}")
        print(f"   Pendentes:         {s['pending']}")
        print(f"   Threads completas: {s['threads_complete']}")
        print(f"   Progresso:         {s['progress_pct']}%")

    if args.next:
        drop = module.get_next_drop()
        if drop:
            print(f"\nPróximo drop (thread {drop['thread_id']}, pos {drop['position']}):")
            print(drop["content"])
        else:
            print("Todos os drops foram entregues.")

    if args.deliver:
        text = module.deliver_next()
        if text:
            print("\n" + text)
        else:
            print("Sem drops pendentes.")

    if not any([args.seed, args.stats, args.next, args.deliver]):
        parser.print_help()


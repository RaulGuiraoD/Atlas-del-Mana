"""Por qué un comandante se juega en cada estilo: qué hace su carta y qué pide al mazo.

No define los estilos (eso es del glosario). Manda explicaciones.json, escrito a mano;
si no, se deduce del papel que tiene en su texto.
"""

import json
import re
from functools import cache
from pathlib import Path

from .estilos import ESTILOS
from .idioma import actual, lista, t
from .models import Rasgo
from .voltron import _alias

A_MANO = Path(__file__).with_name("explicaciones.json")
A_MANO_EN = Path(__file__).with_name("explicaciones_en.json")
MAXIMO = 2
SACRIFICIO = r"sacrifice (?:a|an|another|two|three|five|x|one or more|any number of)\b[^:.\n]*"
NO_SON_CRIATURAS = {"*", "attraction", "aura", "blood", "clue", "equipment", "food", "saga", "treasure", "vehicle"}
TIPO = r"(?-i:(?!(?:Creatures?|Other|Each|Lands?|Artifacts?|Treasures?|Foods?|Clues?|Equipment|Auras?|Sagas?|Vehicles?|Attacking|All)\b)[A-Z][\w-]+)"
GOLPE = r"~ deals (?:combat )?damage to (?:a player|an opponent)"

# estilo: (lo que dice la carta, por qué importa). Se usan las primeras que encajan;
# lo que va detrás de None, solo si no ha salido nada antes.
CAUSAS = {
    "voltron": (
        (rf"whenever {GOLPE}[^.]*draw", "Roba cartas cada vez que conecta un golpe, así que cada equipo que le haga más difícil de parar se paga solo."),
        (rf"whenever {GOLPE}", "Lo bueno llega cuando golpea a un jugador: el mazo gira en torno a que nadie pueda bloquearlo."),
        (r"modified creatures?|if (it's|~ is) modified", "Premia a las criaturas que llevan algo encima, sea un equipo, un aura o un contador, y tu comandante es la única que tienes siempre a mano para ponérselo."),
        (r"put[^.\n]*\+1/\+1 counters? on ~|~ enters with[^.\n]*\+1/\+1 counter", "Crece con contadores que no se van al acabar el turno, así que cada golpe pesa más que el anterior."),
        (r"\bexalted\b|attacks alone", "Premia atacar con una sola criatura, y la mejor candidata es tu comandante."),
        (r"cast a spell that targets ~", "Le conviene que lo señales con tus propios hechizos: cada aura o truco sobre tu comandante da algo más."),
        (r"(?<!non-)\bauras?\b[^.\n]*(attached to ~|enchant)|~ is enchanted|for each aura|(?<!target of )aura spells?", "Pide auras: cuantas más lleve encima, más rápido llegan los 21 puntos."),
        (r"for each (aura and )?equipment|equipment attached to ~|~ is equipped|equip (abilities|cost)|equipment (spells|cards?|you control)", "Trabaja con equipos, que se quedan en la mesa aunque tu comandante caiga y vuelven a servirle después."),
        (r"\bequipment\b|\bequipped\b", "Aprovecha los equipos, y el sitio más natural para llevarlos es tu propio comandante."),
        (r"(?<!non-)\bauras?\b|\benchanted\b", "Aprovecha las auras, y el sitio más natural para ponerlas es tu propio comandante."),
        (r"(^|\n)([a-z ]+, )*double strike|~ (gains?|has)[^.\n]*double strike", "Con daña dos veces, cada punto de fuerza que le sumes vale por dos."),
        None,
        (r"~ gets? \+([1-9]\d*|x)/", "Puede crecer por su cuenta, así que necesita menos ayuda para golpear fuerte."),
        (r"\w", "Él mismo es la amenaza: el mazo lo protege, lo hace crecer y deja que gane a golpes."),
    ),
    "tokens": (
        (r"(at the beginning of|whenever you attack|whenever ~ attacks)[^\n]*\bcreates?\b[^\n]*tokens?", "Fabrica criaturas turno tras turno sin gastar cartas: si nadie lo frena, la mesa se te llena sola."),
        (r"whenever (?!~ attacks|you attack)[^\n]*(?<!opponent )\bcreates?\b[^\n]*tokens?", "Convierte en criaturas algo que tu mazo ya hace a menudo, así que cada jugada deja también cuerpos en la mesa."),
        (r"(^|\n)[^\n:.]*:(?![^\n]*opponent creates)[^\n]*\bcreates?\b[^\n]*tokens?", "Puede crear criaturas siempre que pagues su habilidad, una buena salida para el maná que sobra."),
        (r"when(ever)? ~ enters[^\n]*\bcreates?\b[^\n]*tokens?", "Llega acompañado: por el coste de una sola carta pones más de un cuerpo en la mesa."),
        None,
        (r"\bcreates?\b[^\n]*tokens?", "Crea fichas de criatura, que sirven para atacar, bloquear o sacrificar."),
        (r"tokens? (you control|would be created)|populate", "No solo crea fichas: mejora las que ya tienes o multiplica las nuevas."),
        (r"creatures you control (also )?get \+", "Refuerza a todas tus criaturas a la vez, y eso rinde más cuantas más fichas pequeñas tengas."),
        (r"whenever (a|another|one or more)[^.]*creatures?[^.]* enters?", "Cobra cada vez que entra una criatura, y las fichas son la forma más barata de repetirlo."),
        (r"\w", "Las fichas son lo que pone en marcha su texto, así que el mazo se dedica a producirlas."),
    ),
    "aggro": (
        (r"attacking causes a triggered|dealing combat damage to a player causes", "Dobla lo que se dispara al combatir: cada criatura con un efecto de ataque vale por dos."),
        (r"additional combat phase", "Da combates de más: con la mesa bien puesta, un solo turno puede acabar la partida."),
        (r"whenever (a|one or more|another)[^.\n]*creatures?[^.\n]*deals? combat damage to a player", "Cada criatura que llega a golpear te da algo, así que interesa tener muchas y baratas desde el principio."),
        (r"whenever (a|one or more|another)[^.\n]*creatures? you control[^.\n]*attacks?|whenever you attack|whenever ~ and at least", "Te paga por atacar, incluso si el golpe no llega: quedarse quieto es desaprovecharlo."),
        (r"creatures you control[^.\n]*\bhaste\b", "Tus criaturas atacan el mismo turno en que entran, antes de que la mesa pueda responder."),
        (r"(?<!target )creatures you control (also )?get \+", "Hace más grandes a todas tus criaturas, y hasta las más pequeñas empiezan a preocupar."),
        (r"attacking creatures?[^.\n]*gets? \+|creature you control gets \+", "Hace crecer a tus atacantes, y los rivales tienen que contar con ese golpe de más en cada combate."),
        (r"battle cry|battalion|melee|mentor|myriad|pack tactics", "Su propia habilidad de combate solo hace algo si ataca, y mejor con compañía."),
        None,
        (r"creatures? you control (gain|have)|attacking creatures?", "Da a tus atacantes habilidades que complican los bloqueos."),
        (r"~ attacks", "Su mejor parte solo se activa al atacar, así que quiere entrar en combate cuanto antes."),
        (r"\w", "Rinde cuando hay criaturas atacando, y eso pide empezar pronto."),
    ),
    "tribal": (
        (rf"{TIPO}( \w+)? you control (also )?(get|have|gain)\b|(?-i:other|Other) {TIPO}[^.\n]* (get|have)\b", "Mejora a los suyos: cada criatura de su tipo vale más de lo que cuesta."),
        (rf"whenever [^.,\n]*?{TIPO}[^.\n]*,", "Te da algo cada vez que juegas o usas una criatura de su tipo, así que cuantas más lleves, mejor va."),
        (r"creature type of your choice|choose a creature type|of the chosen type|chosen creature type", "Deja elegir el tipo de criatura, de modo que sirve para casi cualquier familia."),
        (rf"(for each|number of)(?![^.\n]*isn't)[^.\n]*?{TIPO}", "Sus números crecen con cada criatura de su tipo que tengas."),
        None,
        (rf"(search|look at|reveal|from the top)[^\n]*?{TIPO} (creature |permanent )?(cards?|spells?)", "Encuentra criaturas de su tipo en el mazo y hace que nunca falten."),
        (r"\w", "Los tipos de criatura importan en su texto, y el mazo se construye alrededor de ellos."),
    ),
    "contadores": (
        (r"\bexplores?\b", "Explorar reparte contadores o tierras: pase lo que pase, sales ganando."),
        (r"\bproliferate", "Prolifera: suma uno a cada contador que ya tengas repartido, sean de la clase que sean."),
        (r"twice that many|that many plus one|double the number|additional \+1/\+1 counter", "Multiplica los contadores que pones, así que cualquier carta que dé uno pasa a dar más."),
        (r"\+1/\+1 counters? on (each|every)|counters? on each of", "Reparte contadores a todo tu equipo a la vez, no a una sola criatura."),
        (r"remove (a|one|two|three|x|any number of|six)[^.\n]*counters?", "Los contadores son también su moneda: los gasta para usar sus habilidades."),
        (r"counters? on (another|target|up to|a creature|it for)", "Puede poner los contadores donde más falta hagan, no solo sobre sí."),
        (r"with (a|one or more)[^.\n]*counters? on (it|them)|whenever you put", "Premia a las criaturas que ya llevan contadores, así que todo el mazo quiere repartirlos."),
        (r"whenever[^.\n]*put[^.\n]*counters? on ~|at the beginning[^.\n]*put[^.\n]*counters? on ~", "Crece durante la partida: si lo dejan vivo unos turnos, pasa a ser una amenaza seria."),
        None,
        (r"counters?", "Usa contadores, y las cartas que los doblan o los mueven le sacan mucho más partido."),
        (r"\w", "Lo que deja en la mesa son contadores, y las cartas que los doblan o los mueven le sacan mucho más partido."),
    ),
    "vehiculos": (
        (r"vehicles?[^.\n]*you control|vehicles? spells?", "Mejora tus vehículos o los abarata, y a cambio pide criaturas que puedan tripularlos."),
        None,
        (r"\bcrews?\b", "Tiene que ver con tripular, que es justo lo que frena a la mayoría de mazos de vehículos."),
        (r"\w", "Los vehículos aguantan los barridos de criaturas, y este comandante sabe aprovecharlos."),
    ),
    "aristocrats": (
        (rf"(^|\n)(?![^\n:]*\{{)[^\n:]*{SACRIFICIO}(creature|goblin|token|permanent)[^\n:]*:[^\n]*draw", "Sacrifica sin gastar maná y encima roba: cada criatura que ya no te sirve se convierte en otra carta, incluso en respuesta."),
        (rf"(^|\n)(?![^\n:]*\{{)[^\n:]*{SACRIFICIO}[^\n:]*:", "Permite sacrificar sin gastar maná, así que puedes hacerlo en respuesta a un barrido o muchas veces en el mismo turno."),
        (rf"(^|\n)[^\n:]*{SACRIFICIO}[^\n:]*:", "Trae su propia forma de sacrificar y no depende de encontrar otra carta que lo haga."),
        (r"whenever (~ or )?(a|another|one or more)(?![^.,\n]*opponents? controls?)[^.\n]*(creatures?|permanents?)[^.\n]*(dies?\b|put into (a|your) graveyard)", "Cobra cada muerte: con un par de cartas que sacrifiquen, perder criaturas pasa a ser lo que quieres."),
        (r"whenever (you|a player)[^.\n]*sacrifices?", "Te recompensa por cada sacrificio, venga de donde venga."),
        (r"\bexploits?\b", "Explotar es sacrificar al entrar: cada criatura que baja puede cambiar otra que sobre por un efecto."),
        (r"\bcasualty\b", "Con baja, sacrificar una criatura pequeña copia el hechizo que lanzas."),
        (r"\bemerge\b", "Con emerger, sacrificar una criatura rebaja lo que cuesta la siguiente."),
        (r"whenever[^.\n]*\bdies?\b[^\n]*triggers? an additional time|dying causes", "Dobla lo que se dispara cuando muere una criatura: tus cartas de siempre rinden el doble."),
        (r"(when|if|whenever|unless)[^.\n]*sacrifices?|may sacrifice|sacrifices? (a|another|any)", "Pide criaturas que sacrificar, mejor fichas o cartas que quieras ver morir."),
        (r"undying|persist|\bdies?\b[^\n]*(return|put)[^\n]*battlefield", "Hace que lo que muere vuelva, y así cada criatura se puede sacrificar más de una vez."),
        None,
        (r"\bdies\b", "Saca algo de las criaturas que mueren, así que combina con cualquier forma de sacrificarlas."),
        (r"\w", "Pide criaturas que sacrificar, mejor fichas o cartas que quieras ver morir."),
    ),
    "reanimator": (
        (r"(cast|play) (?!this card|~)[^.,\n]*from your graveyard", "Usa tu cementerio como una segunda mano: tirar cartas deja de ser una pérdida."),
        (r"(at the beginning of|whenever)[^\n]*(return|put) (?![^.\n]*land card)[^.\n]*(from|in)[^.\n]*graveyards?[^.\n]*(on)?to the battlefield", "Devuelve cartas a la mesa una y otra vez, no solo al entrar: cuanto más dure, más ventaja saca."),
        (r"(return|put) (?![^.\n]*land card)[^.\n]*(from|in)[^.\n]*graveyards?[^.\n]*(on)?to the battlefield", "Pone cartas en la mesa desde el cementerio y se ahorra pagar lo que cuestan."),
        (r"return[^\n]*graveyard to your hand", "Recupera lo que has perdido y lo devuelve a tu mano, así que aguanta bien las partidas largas."),
        None,
        (r"graveyard", "Mira al cementerio, y lo primero que pide el mazo es una forma rápida de llenarlo."),
        (r"\w", "Trae criaturas desde el cementerio, y el mazo se encarga de que haya buenas donde elegir."),
    ),
    "spellslinger": (
        (r"copy (it|that|target)[^.\n]*", "Copia hechizos: cuanto mejor sea el que lances, más se nota."),
        (r"instant (or|and|and/or) sorcery (card|spell)[^.\n]*(from (your|a) graveyard|flashback)|flashback", "Deja lanzar otra vez instantáneos y conjuros ya usados, de modo que cada uno vale por dos."),
        (r"(instant|sorcery|noncreature)[^.\n]*cost[^.\n]*less", "Abarata tus hechizos y permite encadenar varios en el mismo turno."),
        (r"(first|second|third) spell", "Cuenta los hechizos de cada turno: interesan los baratos, que permiten llegar al número que pide."),
        (r"whenever you cast (or copy )?(an|a|your)[^.\n]*(instant|sorcery|noncreature)|magecraft|prowess", "Cada hechizo que no sea criatura hace algo más que lo que pone, así que incluso los de un maná cuentan."),
        (r"as though (it|they) had flash", "Permite jugar en el turno de los demás y esperar a ver qué hacen."),
        (r"lesson", "Cuenta las Lecciones, que son instantáneos y conjuros, y te empuja a llenar el mazo de ellas."),
        None,
        (r"whenever you cast", "Se activa al lanzar hechizos, así que el mazo quiere poder jugar varios por turno."),
        (r"instant|sorcery|noncreature|spells? you cast", "Da valor a los hechizos que no son criaturas, que serán la mayor parte del mazo."),
        (r"\w", "Los hechizos que no son criaturas son lo que lo mueve."),
    ),
    "enchantress": (
        (r"whenever you cast an? (aura|enchantment)[^.\n]*draw|enchantment spell,[^\n]*draw", "Roba al lanzar encantamientos: el mazo se repone solo mientras construyes la mesa."),
        (r"whenever (an|another|~ or another)[^.,\n]*(enchantment|shrine)[^.,\n]*enters?|constellation|eerie", "Se activa cada vez que entra un encantamiento, además de lo que ya haga esa carta."),
        (r"search your library[^.\n]*(enchantment|aura)", "Busca el encantamiento que necesitas y lo pone directamente en la mesa."),
        (r"(enchantment|aura|saga)[^\n]*graveyard|graveyard[^\n]*(enchantment|aura|saga|curse)|curse", "Recupera encantamientos perdidos, el punto débil habitual de estos mazos."),
        (r"saga", "Trabaja con Sagas, encantamientos que hacen algo distinto cada turno."),
        None,
        (r"\w", "Los encantamientos son difíciles de quitar para muchos rivales, y su texto los aprovecha."),
    ),
    "artefactos": (
        (r"artifact[^.\n]*cost[^.\n]*less", "Abarata los artefactos, y con los más pequeños puedes bajar media mano en un turno."),
        (r"affinity for artifacts|improvise", "Los artefactos que ya tienes ayudan a pagar lo que lanzas: cuantos más bajes al principio, menos cuesta lo grande."),
        (r"sacrifice (an|another|x|two|one or more)[^.\n]*artifacts?|artifact[^.\n]*(put into a graveyard|sacrificed)", "Gasta artefactos a cambio de algo mejor: tesoros, pistas y comida son su combustible."),
        (r"(return|cast|play|search)[^.\n]*artifact[^.\n]*graveyard|artifact cards? in your graveyard", "Recupera artefactos del cementerio, así que destruirlos sirve de poco."),
        (r"whenever you cast an? (artifact|historic)|whenever (an|another|~ or another|one or more)[^.\n]*artifacts?[^.\n]*enter", "Te da algo por cada artefacto que juegas, y los que cuestan uno o cero son los que más cunden."),
        (r"for each artifact|number of artifacts|artifacts? you control", "Cuenta los artefactos que tienes o los mejora: cuantos más, más fuerte."),
        (r"\b(treasure|clue|food|junk|blood|powerstone|mutagen|map|gold)s?\b", "Trabaja con artefactos pequeños, como Tesoros, Pistas o Comida, y las cartas que los cuentan o los sacrifican los convierten en ventaja."),
        (r"historic", "Los artefactos cuentan como históricos, y hay muchos y muy baratos para activarlo."),
        (r"equipment|vehicle", "Se apoya en equipos o vehículos, que también son artefactos y comparten sus ayudas."),
        None,
        (r"\w", "Encaja con los artefactos y con todo lo que los abarata, los busca o los copia."),
    ),
    "tierras": (
        (r"additional lands?", "Deja jugar más de una tierra por turno, así que robar tierras de más es una buena noticia."),
        (r"landfall|whenever (a|another|one or more)[^.\n]*(land|forest|desert|island|swamp|mountain|plains)s?[^.\n]*enters?", "Cada tierra que entra hace algo: las que se sacrifican para buscar otra cuentan dos veces."),
        (r"(play|cast|return|put)[^\n]*lands?[^\n]*graveyard|land cards? (are|is) put into[^\n]*graveyard", "Aprovecha también las tierras del cementerio, así que perderlas no te frena."),
        (r"put[^.\n]*lands?[^.\n]*onto the battlefield|search your library[^.\n]*(land|forest|plains)[^\n]*battlefield", "Pone tierras de más en la mesa y te adelanta un turno o dos al resto."),
        (r"lands? you control (are|become|have|get)|land creatures?", "Convierte tus tierras en criaturas o las mejora, y pasan a ser parte del ataque."),
        None,
        (r"for each[^.\n]*land|number of[^.\n]*lands?|domain|basic land types?", "Se mide por las tierras que tienes, de modo que nunca sobran."),
        (r"\w", "En su texto las tierras hacen algo más que dar maná, así que conviene no quedarse corto."),
    ),
    "blink": (
        (r"triggers? an additional time", "Dobla los efectos de entrada, así que hacer que algo salga y vuelva compensa el doble."),
        (r"(at the beginning of|whenever)[^\n]*exile[^\n]*return", "Hace que algo desaparezca y vuelva turno tras turno, sin gastar cartas."),
        (r"exile[^\n]*return", "Saca una criatura de la mesa y la devuelve: repite su efecto de entrada y, de paso, la salva."),
        (r"when(ever)? ~ enters", "Buena parte de lo que vale está en su entrada, y repetirla es más barato que volver a lanzarlo."),
        None,
        (r"\w", "Rinde más con criaturas que hacen algo al entrar."),
    ),
    "lifegain": (
        (r"whenever you gain life", "Hace algo cada vez que ganas vidas: importan las veces, no la cantidad, así que ganar de una en una es lo mejor."),
        (r"(whenever|at the beginning)[^\n]*you gain", "Gana vidas sin que tengas que gastar cartas, y mantiene en marcha todo lo que dependa de ello."),
        (r"pay (\d+|x) life", "Las vidas que ganas pagan sus propias habilidades."),
        (r"lifelink", "Con vínculo vital, cada golpe hace dos cosas a la vez."),
        None,
        (r"gain[^.\n]*life", "Gana vidas con facilidad, y con las cartas que premian hacerlo pasa de aguantar a ganar."),
        (r"\blife\b", "Mira cuántas vidas tienes, y subirlas es parte del plan."),
        (r"\w", "Ganar vidas es parte del plan."),
    ),
    "superfriends": (
        (r"\bproliferate", "Al proliferar, todos tus planeswalkers suben a la vez y llegan antes a su última habilidad."),
        (r"that many plus one|twice that many", "Tus planeswalkers entran con más lealtad y pueden usar antes sus habilidades grandes."),
        (r"planeswalkers? spells?[^.\n]*less", "Abarata los planeswalkers, que suelen ser lo más caro del mazo."),
        (r"loyalty counters?", "Añade contadores de lealtad y acerca a tus planeswalkers a su última habilidad."),
        (r"planeswalkers? (you control|cards?)|loyalty abilit", "Mejora o encuentra planeswalkers, y con varios en la mesa cada turno hace más cosas."),
        None,
        (r"\w", "Es una buena base para reunir planeswalkers y protegerlos hasta que decidan la partida."),
    ),
    "big-mana": (
        (r"lose unspent mana|don't lose this mana", "Guarda el maná que no gastas, así que un turno tranquilo prepara uno enorme."),
        (r"add [^.\n]*(for each|equal to|that much|an amount|x mana)", "Su maná crece con la partida: al principio ayuda y más tarde permite turnos desproporcionados."),
        (r"\badds?\b (\{[wubrgc]\}|two|three|one mana)", "Produce maná por sí mismo y adelanta las cartas caras uno o más turnos."),
        (r"(^|\n)[^\n:]*\{x\}[^\n:]*:|with \{x\}", "Trabaja con costes de X, y ahí cabe todo el maná que consigas."),
        (r"cost[^.\n]*less", "Rebaja lo que cuestan tus hechizos: lo caro empieza a caber en los turnos normales."),
        (r"mana value [4-9] or greater", "Premia las cartas caras, de modo que el mazo necesita llegar a ellas cuanto antes."),
        (r"cascade|rather than pay|without paying", "Lanza cosas sin pagar su coste, y por eso conviene llenar el mazo de cartas grandes."),
        (r"treasure", "Va dejando Tesoros, que son maná guardado para el turno en que haga falta."),
        None,
        (r"tap[^.\n]*for mana", "Saca más maná de lo que ya tienes en la mesa."),
        (r"\w", "Cuesta mucho o pide mucho maná, y el mazo se construye para llegar antes que nadie."),
    ),
    "robo": (
        (r"whenever you draw[^.\n]*(card|your second)", "Hace algo cada vez que robas, así que cada carta de más vale por dos."),
        (r"whenever an opponent draws", "Le importa lo que se roba en toda la mesa, no solo tu mano."),
        (r"no maximum hand size", "Te quita el límite de mano: puedes guardar todo lo que robes."),
        (r"whenever[^\n]*draws? (a|two|three|that many|cards|x)", "Roba por algo que ya ibas a hacer, y por eso es difícil quedarse sin jugadas."),
        (r"(^|\n)[^\n:]*:[^\n]*draws?", "Lleva el robo incorporado y puedes usarlo cuando te sobre maná."),
        (r"draws?[^\n]*(equal|for each|x cards|that many)", "Puede robar muchas cartas de una vez si preparas bien el momento."),
        (r"investigate|clue", "Investiga, y cada Pista es una carta guardada para cuando sobre maná."),
        None,
        (r"\bdraws?\b|into your hand", "Llena la mano por su cuenta, así que el mazo puede gastar cartas sin miedo."),
        (r"\w", "Pide robar más de lo normal, y te lo devuelve con creces."),
    ),
    "wheels": (
        (r"whenever an opponent draws[^\n]*(damage|loses?)|whenever a player draws[^\n]*(damage|loses?)", "Castiga cada carta que roban los demás: hacer que todos cambien de mano pasa a ser un ataque."),
        (r"whenever you draw", "Cobra por cada carta que robas, y cambiar la mano entera son siete de golpe."),
        (r"whenever an opponent discards", "Se aprovecha de lo que descartan los demás, y vaciar varias manos a la vez es lo que más le da."),
        (r"whenever you discard|you've discarded|discarded (a|one|this)", "Saca algo de cada carta que descartas, así que tirar la mano entera es ganancia."),
        (r"discards? (their|your|his|her) hand", "Vacía manos por sí mismo y te deja preparado para salir mejor del cambio."),
        (r"(opponent|player)s? discards?", "Hace descartar a los demás, y las cartas que cambian manos enteras multiplican ese efecto."),
        None,
        (r"\w", "Se beneficia de que las manos se descarten y se vuelvan a llenar."),
    ),
    "mill": (
        (r"(opponent|player)s? (each )?mills?", "Tira cartas de las bibliotecas de los demás a su cementerio: puede ser el plan para ganar o la forma de tener de dónde elegir."),
        (r"whenever[^.,\n]*(\bmills?\b|put into[^.,\n]*graveyard[^.,\n]*from (your|their|a|an opponent's) library|graveyard from anywhere)|milled this (way|turn)", "Saca algo cada vez que caen cartas de la biblioteca al cementerio."),
        (r"\bmill\b|surveil", "Manda tus propias cartas al cementerio para usarlas desde allí: aquí la biblioteca también es un recurso."),
        (r"exiles? the top", "Quita cartas de lo alto de las bibliotecas y las deja fuera de la partida, sin forma fácil de recuperarlas."),
        None,
        (r"graveyard", "Se alimenta de lo que hay en los cementerios, y tirar cartas de la biblioteca es la forma más rápida de llenarlos."),
        (r"\w", "Encaja con las cartas que vacían bibliotecas."),
    ),
    "copias": (
        (r"copy (it|that|target)[^.\n]*(spell|ability)|copy (it|that)\b", "Duplica hechizos o habilidades, y con el objetivo adecuado una carta hace el trabajo de dos."),
        (r"\bstorm\b|replicate|demonstrate|casualty|conspire", "Da a tus hechizos una forma de copiarse, así que el siguiente que lances puede contar varias veces."),
        (r"\bencore\b|myriad", "Crea una copia que ataca a cada rival, y todas repiten lo que hagan al entrar o al golpear."),
        (r"tokens? that('s| are|'re) (a )?cop(y|ies)[^.\n]*", "Crea copias de criaturas: elige bien a cuál, porque sus efectos de entrada también se repiten."),
        (r"~[^.\n]*(as|becomes?|become) a copy", "Puede convertirse en copia de otra criatura, así que vale tanto como la mejor que tenga a su alcance."),
        None,
        (r"\bcopy\b|\bcopies\b|populate|offspring", "Multiplica lo que ya tienes, así que gana con cartas que valen la pena por duplicado."),
        (r"\w", "Cada cosa buena que juegues puede acabar valiendo por dos."),
    ),
    "theft": (
        (r"gain(s)? control", "Se queda con cosas de los demás: les quita una amenaza y te la da a ti."),
        (r"(opponent|player|don't own|they own)[^\n]*(you may|you can) (cast|play)|(cast|play)[^.\n]*(opponents?|player's)", "Juega con las cartas de los rivales, así que cada partida tu mazo hace algo distinto."),
        None,
        (r"graveyard", "Usa los cementerios de los demás como si fueran tuyos."),
        (r"don't own", "Mejora lo que controlas sin ser tuyo, y por eso el mazo quiere tomar prestado todo lo posible."),
        (r"\w", "Se apoya en las cartas de tus oponentes más que en las tuyas."),
    ),
    "exilio": (
        (r"whenever you (cast|play)[^.\n]*from exile|whenever you[^.\n]*from anywhere other than your hand|paradox", "Te paga por jugar cartas que no salen de tu mano, y exiliarlas de lo alto del mazo es la forma más cómoda de tenerlas."),
        (r"(at the beginning of|whenever)[^\n]*exile[^\n]*(cast|play)", "Te da cartas nuevas para jugar una y otra vez, pero con prisa: lo que no uses a tiempo se pierde."),
        (r"exile[^\n]*(cast|play)", "Exilia cartas y deja jugarlas desde allí, una manera de robar que no pasa por la mano."),
        (r"junk", "Cada Chatarra exilia una carta que puedes jugar ese turno."),
        None,
        (r"\w", "Juega cartas desde el exilio, un sitio donde los rivales casi nunca pueden tocarlas."),
    ),
    "control": (
        (r"counter target|counter that", "Contrarresta desde la mesa, así que los demás tienen que jugar contando siempre con ello."),
        (r"(destroy|exile) all|each (other )?creature[^.\n]*-\d|creatures[^.\n]*get -", "Puede limpiar la mesa por sí mismo, y el mazo se prepara para quedar mejor que nadie después."),
        (r"(^|\n)[^\n:.]*:(?! exile ~)[^\n]*((destroy|exile|tap|return) (up to \w+ )?(other )?(target|x target)(?![^.\n]*you control)|damage[^.\n]*to (any|target|one|each)|gets? -)", "Puede quitar amenazas con una habilidad, sin gastar una carta cada vez."),
        (r"whenever a creature an opponent controls dies", "Te recompensa por eliminar criaturas ajenas, algo que un mazo de control ya hace todo el rato."),
        (r"(opponent|player)s?[^.\n]*discards?", "Ataca la mano del rival: lo que descarta no hay que pararlo después."),
        (r"(destroy|exile)s? (up to \w+ )?(other )?(target|another)(?![^.\n]*you control)|return[^.\n]*owner's hand", "Quita de en medio lo más peligroso sin tener que gastar otra carta."),
        (r"opponents?[^.\n]*(cost|can't)", "Hace que a los rivales les cueste más jugar y te da tiempo para llegar a tus cartas buenas."),
        None,
        (r"damage[^\n]*(\bcreature|any target|divided)", "Reparte daño donde hace falta y mantiene a raya a las criaturas pequeñas."),
        (r"\w", "Prefiere partidas largas, en las que responder bien vale más que correr."),
    ),
    "stax": (
        (r"spells[^.\n]*costs?[^.\n]*more|unless[^.\n]*pays?", "Encarece lo que hacen los demás; pocas veces lo para del todo, pero les hace perder turnos."),
        (r"can't (cast|be cast)|only[^.\n]*cast", "Prohíbe jugar ciertas cosas, así que el mazo se construye para no necesitarlas."),
        (r"don't untap|doesn't untap|skips?|enter tapped", "Juega con lo que se gira y se endereza: los demás hacen menos cada turno que tú."),
        (r"can't (attack|block)", "Limita quién puede atacar y a quién, y eso frena a los mazos que van rápido."),
        (r"can't be activated|can't (gain|search|draw|pay)|lose all abilities|can't be the targets?", "Apaga una parte del juego que muchos mazos dan por segura."),
        (r"(each|that|target) (player|opponent)[^.\n]*sacrifices?|unless[^.\n]*sacrifices?", "Obliga a los demás a desprenderse de cosas, y tú vas preparado para ello."),
        (r"opponents?[^.\n]*maximum hand size|(opponent|target player)[^.\n]*discards?", "Deja a los demás con pocas cartas entre las que elegir."),
        None,
        (r"\w", "Incomoda a los demás más que a ti, y el mazo se construye para aprovecharlo."),
    ),
    "group-hug": (
        (r"each player[^.\n]*draws?|each opponent[^.\n]*draws?|that player draws", "Reparte cartas a toda la mesa: nadie tiene prisa por quitarte de en medio y tú eliges cuándo aprovecharlo."),
        (r"each player[^.\n]*(add|land|creates?|puts?)|target opponent[^.\n]*(may|creates?|gains?|draws?)", "Hace regalos, y los regalos bien elegidos se cobran en favores."),
        None,
        (r"\w", "Ayuda a los demás por el camino, y eso compra tiempo mientras montas lo tuyo."),
    ),
    "group-slug": (
        (r"whenever you gain life[^.\n]*(opponent|player)[^.\n]*loses?", "Cada vida que ganas la pierde un rival, así que curarte es tu forma de atacar."),
        (r"(whenever|at the beginning)[^\n]*(damage to each opponent|each opponent loses|damage to that player|that player loses|opponent loses)", "Hace daño sin atacar, poco a poco: aunque la mesa se atasque, la partida corre a tu favor."),
        (r"that much damage plus|double that damage|twice that much damage|deals damage equal to ~'s power instead", "Aumenta el daño que ya hacen tus otras cartas, y hasta los pinchazos de un punto duelen."),
        (r"life (your )?opponents? (have |has )?lost|opponent lost life", "Se activa cuando los rivales pierden vidas, y lo más fiable es quitárselas a todos a la vez."),
        (r"(damage to each|each opponent loses|each (player|opponent))", "Golpea a todos los rivales a la vez, sin tener que elegir a quién atacar."),
        None,
        (r"\w", "Va quitando vidas a la mesa entera, y eso acorta las partidas largas."),
    ),
    "politica": (
        (r"\bgoad", "Obliga a las criaturas ajenas a atacar a otros, y mientras tanto nadie mira hacia ti."),
        (r"monarch", "Reparte la corona del monarca: da una carta por turno a quien la tenga, y todos querrán quitártela."),
        (r"\bvot", "Hace votar a la mesa, y buena parte de la partida está en convencer a los demás."),
        (r"tempting offer|choose a (second )?player|opponent of your choice|any player may|target opponent (may|gains|creates|draws|becomes)", "Te deja decidir a quién ayuda y a quién perjudica: es una carta para negociar."),
        None,
        (r"\w", "Funciona mejor hablando con la mesa que atacándola."),
    ),
    "pillowfort": (
        (r"can't attack you", "Pone precio a atacarte o lo impide, y los demás se buscan otro objetivo."),
        (r"whenever[^.\n]*attacks? you|deals? (combat )?damage to you", "Quien te ataca lo paga, y con eso suele bastar para que elijan a otro."),
        (r"prevent", "Anula el daño, así que los ataques contra ti sirven de poco."),
        (r"monarch", "Ser el monarca te da cartas, pero solo si nadie consigue golpearte: hay que proteger el trono."),
        None,
        (r"\w", "Quita a los demás las ganas de atacarte mientras preparas tu plan."),
    ),
    "caos": (
        (r"flips?", "Se juega a cara o cruz: hay cartas que mejoran tus lanzamientos, y con ellas la suerte cuenta menos."),
        (r"\broll|\bdice|\bd20", "Tira dados, y las cartas que dejan repetir o sumar convierten el azar en un plan."),
        (r"random", "Deja la elección al azar: difícil de prever para los demás, y también para ti."),
        None,
        (r"\w", "Cambia la partida de formas que nadie puede prever."),
    ),
    "combo": ((r"", "Entra en varios combos conocidos de pocas piezas dentro de sus colores: con tu comandante siempre a mano, ya tienes la primera."),
        (r"sacrifice[^:\n]*creature[^:\n]*:", "Su sitio en ellos suele ser el de sacrificar una y otra vez a una criatura que vuelve."),
        (r"\badds? [^.\n]*(\{|mana)", "Lo que aporta es maná: una carta que lo enderece o lo repita puede cerrar el círculo."),
        (r"\buntap (target|another|all|up to|each)", "Endereza cosas, y casi todos los bucles de maná infinito empiezan por ahí."),
        (r"whenever[^\n]*(damage to (any|each|target|that)|(opponent|player) loses (?!the game))", "Aporta el remate: convierte algo que se repite sin fin en vidas perdidas."),
        (r"whenever[^\n]*,[^\n]*\bdraws? (a|two|that)", "Aporta cartas: si algo se repite sin fin, robas el mazo entero."),
        (r"\bcopy\b|\bcopies\b|copy of", "Lo que aporta son copias, que se enganchan con facilidad a cartas que se enderezan o vuelven."),
    ),
    "alt-win": (
        (r"you win the game", "Su propio texto puede darte la partida, sin importar cuántas vidas queden en la mesa."),
        (r"loses the game", "Puede eliminar a un jugador de golpe, tenga las vidas que tenga."),
        (r"\bproliferate", "Con un solo contador de veneno en cada rival, proliferar hace el resto: a los diez pierden."),
        (r"infect|toxic|poison", "Gana con veneno: bastan diez contadores, aunque el rival siga con 40 vidas."),
        (r"twice that many|that many plus one", "También multiplica los contadores de veneno, y diez bastan para eliminar a un jugador."),
        None,
        (r"\w", "Tiene un camino a la victoria que no pasa por quitar vidas."),
    ),
}


@cache
def a_mano():
    return json.loads(A_MANO.read_text(encoding="utf-8"))


@cache
def a_mano_en():
    return json.loads(A_MANO_EN.read_text(encoding="utf-8"))


def _texto(carta):
    sin = re.sub(r"\([^)]*\)", "", carta.texto_en)
    return re.sub(rf"\b(?:{_alias(carta.nombre_en)}|this creature)(?!\w)", "~", sin)


def principal(carta):
    """El estilo de siempre, solo si se ha comprobado a mano."""
    return a_mano().get(carta.nombre_en, {}).get("principal", "")


def _causas(texto, clave):
    frases, cuantas = [], MAXIMO
    for causa in CAUSAS[clave]:
        if causa is None:
            if frases:
                break
            cuantas = 1
            continue
        patron, frase = causa
        if re.search(patron, texto, re.IGNORECASE):
            frases.append(t(frase))
        if len(frases) == cuantas:
            break
    return frases


def _tipos(texto):
    """Los tipos de criatura que nombra la carta, en el orden en que aparecen."""
    texto = re.sub(r"(?m)^[^\n—]*— ", "", texto)
    sitios = {}
    for clave, en, es in Rasgo.objects.filter(grupo="raza").exclude(clave__in=NO_SON_CRIATURAS).values_list("clave", "nombre_en", "nombre_es"):
        raiz = re.escape(re.sub(r"(f|fe|y)$", "", en))
        if m := re.search(rf"(?<!non-)\b(?:{re.escape(en)}(?:s|es)?|{raiz}(?:ves|ies))\b", texto):
            sitios[en if actual() == "en" else es or en] = m.start()
    nombres = sorted(sitios, key=sitios.get)
    if not 0 < len(nombres) <= 5:
        return []
    return [t("Tipos que nombra: {tipos}." if len(nombres) > 1 else "Tipo que nombra: {tipos}.", tipos=lista(nombres))]


def explicar(carta, clave):
    """Una o dos frases, de la más propia de la carta a la más general."""
    escritas = a_mano_en() if actual() == "en" else a_mano()
    if propia := escritas.get(carta.nombre_en, {}).get(clave):
        return propia
    texto = _texto(carta)
    frases = _causas(texto, clave)
    if clave == "tribal":
        frases += _tipos(texto)
    return " ".join(frases)


assert set(CAUSAS) == set(ESTILOS)

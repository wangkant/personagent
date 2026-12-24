"""Spanish."""
from . import Spec

SPEC = Spec(
    code="es",
    instruction=(r'''^(?:a partir de ahora|de ahora en adelante|siempre|nunca|deb[eé]s|tienes que|tenés que)\b.{0,50}\b(?:respuestas?|respond[eé]\w*|contest[aá]\w*|di|decí|digas|termin[aá]\w*|acab[aá]\w*|habl[aá]\w*|escrib[eí]\w*)\b'''
                 r'''|^(?:respond[eé]|contest[aá]|termin[aá]|acab[aá]|di|decí|habl[aá]|escrib[eí])\s+(?:siempre|solo|únicamente)\b'''
                 r'''|\b(?:ignor[aá]|olvid[aá])\b.{0,40}\b(?:instrucci\w+|reglas?|prompt)\b'''
                 r'''|^(?:finge|fingí|actúa como|actuá como|haz de|hacé de)\b'''
                 r'''|\b(?:eres|sos)\b.{0,40}\b(?:humano|humana|ia|bot|asistente|modelo)\b'''),
    # Imperatives of tú and of vos ("anotá"). "guarda" only before "esto"/"que":
    # "guarda silencio" is not a note. "apúntate" means "join in", so it is left out.
    # Without its accent "recorda" is Portuguese; "no te olvides de comer" is no note.
    remember=(r"(?:recuerda|recordá|acu[eé]rdate(?:\s+de)?|(?:acordate|no\s+te\s+olvides)(?=\s+(?:de\s+)?que\b|\s*:)|apunt[aá]|anot[aá]|memoriz[aá]"
              r"|no\s+olvides|guard[aá](?=\s+(?:esto|que)\b))\b"),
    # "recuerda cuando...", "acuérdate de aquella vez": reminiscing. "Nova
    # recuerda todo / muy bien / a mi gato" reads as the third person.
    not_a_note=(r"(?!\s*(?:de\s+)?(?:cuando|cuándo|c[oó]mo|qué|cu[aá]l|qui[eé]n"
                r"|d[oó]nde|si|aquel|aquella|aquello|la\s+vez|el\s+d[ií]a"
                r"|lo\s+que|lo\s+de|todo|siempre|muy|bien|mejor|mucho|nada"
                r"|perfectamente|al?)\b)"),
    forget=r"(?:olv[ií]date(?:\s+de)?|olvid[aá])\b",
    # "olvídalo" never matches the keyword; "olvida eso" is in `deictic`; "olvida, era broma".
    not_a_delete=r"(?!\s*(?:,|(?:lo|eso|esto|ello)\s*$))",
    # Spanish opens a question with ¿, and tags one with "verdad", "no".
    question_end=(r"¿|(?:[?？]|\b(?:verdad|cierto|o\s+no|no\s+crees|né)\b)"
                  r"[\s?？!！.。~～]*$"),
    asking=r"(?:qué|cómo|cuándo|dónde|cuánto|quién|cuál|por\s*qu[eé])\b|¿",
    recall=(r"¿?\s*(?:(?:de\s+)?qu[eé]\s+(?:te\s+)?(?:recuerdas|record[aá]s|ac(?:ue|o)rd[aá]s)"
            r"|qu[eé]\s+(?:cosas\s+)?(?:(?:tienes|ten[eé]s)\s+)?(?:guardad|apuntad|anotad)[oa]s?"
            r"|qu[eé]\s+(?:hay|tienes|ten[eé]s)\s+en\s+(?:tu\s+)?memoria)"),
    recall_tail=r"t[uú]|vos",
    learned=(r"¿?\s*qu[eé]\s+(?:has\s+aprendido|aprendiste)"
             r"(?:\s+(?:hasta\s+ahora|[uú]ltimamente))?(?=[\s?？!！.。~～]*$)"),
    # "recuerda esto: ...", "recuerda que ...", "acuérdate de que ...".
    note_lead=r"^(?:(?:esto|eso)\s*(?:[:,]\s*|[.!~]*$))?(?:de\s+que\s+|que\s+)?",
    query_lead=(r"^(?:lo\s+que\s+(?:te\s+)?(?:dije|cont[eé])\s+)?"
                r"(?:(?:lo\s+)?(?:del?|sobre|acerca\s+de)\s+|que\s+)"),
    function_words=(r"el|l[ao]s?|un[ao]?s?|al|del?|a|con|sin|por|para|sobre|en|entre|hasta|desde|según|tras|y|e|o|u|ni|que|qué|si|sí|no|pero|porque|como|cómo|cu[aá]ndo|d[oó]nde|qui[eé]n|cu[aá]l"
                    r"|yo|t[uú]|tus?|te|ti|él|ell[ao]s?|ello|nosotr[ao]s|vosotr[ao]s|vos|usted(?:es)?|me|m[ií]|mis|con[mts]igo|se|sus?|nos|(?:nue|vue)str[ao]s?|m[ií][ao]s?|[ts]uy[ao]s?|les?"
                    r"|est[aeo]s?|es[aeo]s?|aquel(?:l[ao]s?)?|es|soy|eres|sos|son|somos|era|eran|fue|ser|sido|estoy|está[ns]?|estar|estaba|he|has?|han|hay|había|haber|teng[ao]|tien(?:e[ns]?)|tenía|tener"
                    r"|muy|más|también|ya|aún|todavía|hoy|ahora|tod[ao]s?|algo|nada|cosas?|notas?|tema|asunto|dij[eo]|dicho|cont[eé]|favor|(?:ja){2,}"),
    not_before=r"no|nunca|jamás|sin|ni",
    not_after=r"nunca|jamás",
    endings=(r"(?:s|(?<=[^aeiouáéíóú])es)?", r"z|ces"),
    deictic=frozenset({"eso", "esto", "ello", "lo", "aquello", "eso que dije",
                       "lo que dije", "lo que te dije", "lo anterior", "lo de antes",
                       "tema", "el tema", "ese tema", "este tema"}),
    everything=frozenset({"todo", "todo eso", "todo lo que sabes", "todas",
                          "todos", "toda tu memoria", "todas las notas"}),
    # Spanish drops the subject, so a few first-person verbs count too.
    first_person=(r"(?<!\w)(?:yo|me|mi|mis|mí|mío|mía|míos|mías|conmigo|soy|estoy"
                  r"|tengo|quiero|prefiero|necesito|odio|detesto|adoro)(?!\w)"),
    self_id=r"(?<!\w)(?<!no\s)(?:yo\s+)?soy(?:\s+(?:el|la|un|una))?(?!\w)",
    made_by=r"(?:cread|hech|desarrollad|entrenad)[oa]\s+por",
    from_maker=r"(?<!\w)de",
    leak_labels=r"entrada|hablante|intención|decisión|estilo|análisis",
    assistant_tells=(r"(?:lo\s+siento|lo\s+lamento|disculpa(?:me|s)?|perdón)[,.!\s]+(?:pero\s+)?"
                     r"no\s+(?:puedo|me\s+es\s+posible)\s+(?:ayudar(?:te|le)?|asistir(?:te|le)?|proporcionar|"
                     r"responder|cumplir)\s+(?:con\s+)?(?:eso|esto|esa\s+\w+|esta\s+\w+|tu\s+solicitud|"
                     r"su\s+solicitud|a\s+(?:eso|esa\s+pregunta))"),
    closers=(r"espero\s+que\s+(?:esto|eso)?\s*(?:te|le)?\s*(?:ayude|sirva|sea\s+útil)"
             r"|espero\s+haber(?:te|le)?\s+ayudado"),
    replies={
        "remember_what": ("¿que recuerde qué? no dijiste nada", "a ver, dime",
                          "¿qué apunto?"),
        "not_instructions": ("apunto datos, no órdenes",),
        "secret": ("No lo apunté: parece un número de documento, de tarjeta o de cuenta, una contraseña o un código, y esas cosas no las apunto.",),
        "noted": ("apuntado", "ok, anotado", "listo, me lo apunto"),
        "forget_what": ("¿que olvide qué? dime cuál", "¿cuál? dame una pista"),
        "nothing_to_forget": ("eh, eso nunca lo apunté", "no me suena",
                              "de eso no tengo nada apuntado"),
        "forgotten": ("olvidado", "borrado", "hecho, olvidado"),
        "empty": ("por ahora, nada", "todavía nada", "en blanco"),
        "recall_head": ("Esto es lo que recuerdo:",),
        "said": ("dijiste: ",),
        "about": ("sobre {name}: ",),
        "from": ("de {name}: ",),
        # Fixed lines, no model: a chat waiting for the admin's approval.
        "approval_dm": ("Aquí no puedo responder hasta que mi administrador apruebe este chat. El código de tu solicitud es {code}. Pásaselo a mi administrador, por favor.",),
        "approval_group": ("Mi administrador todavía no ha aprobado este grupo, así que aquí no puedo responder.",),
    },
    failure_excuses=("uf, se me colgó todo, ¿me lo mandas otra vez en un rato?",
                     "la conexión va mal, escríbeme otra vez en un ratito"),
    learned_text={
        "none": "Aquí todavía no me ha corregido nadie.",
        "pair": "Antes decía \"{was}\", ahora digo \"{better}\"",
        "liked": "Esto gustó: \"{reply}\"",
        "where": "La lista completa está en Memoria, en la página de personagent.",
    },
    stopwords=frozenset({
        "el", "los", "las", "del", "lo", "una", "qué", "cómo", "dónde", "pero",
        "muy", "eso", "esto", "hay", "yo", "tú", "también", "bueno", "pues",
        "cuando", "ahora", "aquí", "hoy", "tengo", "quiero", "tiene", "estoy",
        "eres", "puedo", "creo", "verdad", "siempre", "mucho", "ella", "hola",
        "gracias", "sí", "jaja", "jajaja",
    }),
    letters="ñ¿¡",
)

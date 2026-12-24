"""Brazilian Portuguese."""
from . import Spec

SPEC = Spec(
    code="pt-BR",
    instruction=(r'''^(?:a partir de agora|de agora em diante|sempre|nunca|você deve|você tem que)\b.{0,50}\b(?:respost\w*|respond\w*|diga\w*|fale\w*|escrev\w*|termin\w*)\b'''
                 r'''|^(?:responda|termine|diga|fale|escreva)\s+(?:sempre|só|somente|apenas)\b'''
                 r'''|\b(?:ignore|esqueça)\b.{0,40}\b(?:instruç\w+|regras?|prompt)\b'''
                 r'''|^(?:finja|aja como|faça o papel)\b'''
                 r'''|\bvocê é\b.{0,40}\b(?:humano|humana|ia|bot|assistente|modelo)\b'''),
    # "anota aí", "lembra que", "lembre-se de que", "não esquece que". No
    # "grave" (English) and no "memoriza"/"memorize" (Spanish, English).
    remember=(r"(?:n[ãa]o\s+esque[cç][ae]|lembr[ae](?:-se)?|anot[ae](?:\s+a[ií])?"
              r"|guard[ae](?:\s+a[ií])?|grava(?:\s+a[ií])?)(?![\w-])"),
    # "lembra quando...", "lembra da festa", "lembra que a gente...": reminiscing.
    not_a_note=(r"(?!\s*[,:]?\s*(?:quando|como|onde|quem|qual|se|o\s+que|aquel[ae]s?"
                r"|aquilo|daquel[ae]s?|daquilo|disso|disto|de\s+mim|me|segredo|sil[êe]ncio"
                r"|(?:isso\s+)?pra\s+(?:voc[êe]|vc|ti)"
                r"|que\s+(?:a\s+gente|n[óo]s|voc[êe]|vc)|d[aoe]s?(?!\s+que\b))\b)"),
    forget=r"(?:esque[cç][ae])\b",
    # "esquece isso", "esquece aí", "esquece, deixa pra lá": never mind.
    not_a_delete=(r"(?!\s*,|\s*[.!]?\s*(?:isso|isto|aquilo(?!\s+(?:de|sobre)\b)|disso|a[ií]|l[áa]|deixa"
                  r"|pra\s+l[áa]|tudo\s+isso)\b)"),
    recall=(r"(?:o|do)\s+que\s+(?:voc[êe]|vc|tu)\s+(?:se\s+)?lembra(?:\s+de\s+mim)?"
            r"|o\s+que\s+(?:tem|t[áa])\s+na\s+(?:sua|tua)\s+mem[óo]ria"
            r"|o\s+que\s+(?:voc[êe]|vc|tu)\s+(?:guardou|anotou)"),
    recall_tail=r"a[ií]|hein|ent[ãa]o",
    # Anchored: "o que você aprendeu na escola" is chat, not the summary.
    learned=(r"(?:o\s+)?que\s+(?:voc[êe]|vc|tu)\s+(?:j[áa]\s+)?aprendeu"
             r"(?:\s+(?:at[ée]\s+agora|comigo|com\s+a\s+gente|a[ií]))?"
             r"\s*[?!.~]*$"),
    # Questions often drop the mark and end on a tag: "né", "não é", "lembra".
    question_end=(r"[?？][\s?？!！.。~～]*$"
                  r"|\b(?:n[ée]|n[ãa]o\s+[ée]|sabe|lembra|certo|hein)[\s!.~]*$"),
    asking=r"\b(?:como|por\s*qu[eê]|pq|onde|qual|quais|quem|o\s+que|e\s+se|ser[áa]\s+que)\b",
    note_lead=(r"^(?:(?:de\s+que|que|a[ií]|isso|isto|l[áa]|pra\s+mim|por\s+favor|pfv)"
               r"(?:\s*[:,]\s*|\s+|$))+"),
    query_lead=(r"^(?:(?:o\s+lance\s+d[aoe]s?|a\s+parte\s+d[aoe]s?|aquilo\s+(?:de|sobre)"
                r"|a\s+d[aoe]s?|o\s+d[aoe]s?|sobre|d[aoe]s?|que|as|os|a|o)\s+)+"),
    function_words=(r"[oa]s?|ao?s?|às?|uma?s?|uns|d[eoa]s?|em|n[oa]s?|num(?:a|as)?|nuns|pel[oa]s?|pr[aoó]s?|para|com|sem|sobre|entre|até|desde|e|ou|mas|que|quê|se|n[ãa]o|nem|porque|pq|como|quando|onde|quem|qual"
                    r"|eu|tu|voc[êe]s?|vcs?|cê|el[ea]s?|nós|gente|me|mim|t[ei]|contigo|comigo|consigo|lhes?|si|meus?|minhas?|teus?|tuas?|seus?|suas?|noss[oa]s?|del[ea]s?"
                    r"|(?:n|d)?(?:est|ess|aquel)[ea]s?|[nd]?(?:isso|isto|aquilo)|é|são|sou|era|eram|foi|foram|ser|sido|est(?:á|ão|ou|ava|ar)|t[áaôo]|t[eê]m|tenho|tinha|ter|há"
                    r"|muito|mais|também|tambem|tbm|já|ainda|só|hoje|agora|tudo|tod[oa]s?|algo|nada|coisas?|notas?|lance|parte|assunto|disse|falei|contei|favor|pfv|aí|lá|k{3,}|rs"),
    not_before=r"n[ãa]o|nunca|jamais|sem|nem",
    not_after=r"n[ãa]o|nunca",
    endings=(r"(?:s|(?<=[^aeiouáéíóú])es)?", r"m|ns", r"[ãa]o|[õo]es|[ãa]es|[ãa]os", r"l|is"),
    deictic=frozenset({"isso", "isto", "aquilo", "disso", "disto", "daquilo",
                       "esse", "essa", "este", "esta", "isso aí", "isso ai",
                       "esse aí", "essa aí", "aquilo lá", "ele", "ela"}),
    everything=frozenset({"tudo", "tudo isso", "tudinho", "todas", "todos",
                          "tudo que você sabe", "tudo que vc sabe"}),
    first_person=r"(?<![\w'])(?:eu|me|mim|comigo|meu|meus|minha|minhas)(?![\w'])",
    self_id=r"(?<!\w)(?<!não\s)(?<!nao\s)(?:eu\s+)?sou(?:\s+(?:o|a|um|uma))?(?!\w)",
    made_by=r"(?:criad|desenvolvid|treinad|feit)[oa]\s+(?:pela?|por)",
    from_maker=r"(?<!\w)(?:da|do|de)",
    leak_labels=r"entrada|falante|intenção|decisão|estilo|análise",
    assistant_tells=(r"(?:desculpe|me\s+desculpe|sinto\s+muito|lamento)[,.!\s]+(?:mas\s+)?(?:eu\s+)?"
                     r"não\s+(?:posso|consigo|sou\s+capaz\s+de)\s+(?:te\s+|lhe\s+)?"
                     r"(?:ajudar|responder|fornecer|atender|auxiliar)\s+(?:com\s+|a\s+)?"
                     r"(?:isso|isto|essa\s+\w+|esta\s+\w+|sua\s+solicitação|seu\s+pedido)"),
    closers=(r"espero\s+que\s+(?:isso|isto)\s+(?:te\s+|lhe\s+)?(?:ajude|seja\s+útil)"
             r"|espero\s+ter\s+ajudado"),
    replies={
        "remember_what": ("lembrar o quê? você não falou nada", "fala aí, anotar o quê?"),
        "not_instructions": ("eu guardo fatos, não ordens",),
        "secret": ("Não anotei: parece número de documento, de cartão ou de conta, senha ou código, e isso eu não anoto.",),
        "noted": ("anotado", "beleza, guardei", "tá anotado"),
        "forget_what": ("esquecer o quê exatamente?", "qual delas? explica melhor"),
        "nothing_to_forget": ("hm, nunca anotei isso", "não lembro disso não",
                              "não achei nada pra esquecer"),
        "forgotten": ("esqueci", "apagado", "já era", "foi"),
        "empty": ("por enquanto, nada", "ainda não anotei nada"),
        "recall_head": ("Olha o que eu lembro:",),
        "said": ("você disse: ",),
        "about": ("sobre {name}: ",),
        "from": ("de {name}: ",),
        # Fixed lines, no model: a chat waiting for the admin's approval.
        "approval_dm": ("Só consigo responder aqui depois que meu administrador aprovar esta conversa. O código do seu pedido é {code}. Manda esse código pro meu administrador, por favor.",),
        "approval_group": ("Meu administrador ainda não aprovou este grupo, então não posso responder aqui.",),
    },
    failure_excuses=("travei aqui, me chama de novo daqui a pouco",
                     "a net tá zoada, manda de novo daqui a um minutinho?"),
    # "label: {n}" throughout, so no count needs singular or plural.
    learned_text={
        "none": "Ninguém me corrigiu por aqui ainda.",
        "pair": "Antes eu dizia \"{was}\", agora digo \"{better}\"",
        "liked": "Essa agradou: \"{reply}\"",
        "where": "A lista completa está em Memória, na página do personagent.",
    },
    stopwords=frozenset({
        "não", "nao", "você", "voce", "vc", "tá", "ta", "tô", "né", "pra", "tenho",
        "isso", "muito", "também", "tambem", "tbm", "agora", "aqui", "gente",
        "eu", "ela", "uma", "meu", "minha", "então", "ainda", "já", "só",
        "hoje", "amanhã", "ontem", "vou", "vai", "estou", "quero", "tudo", "kkk",
        "kkkk", "rs", "beleza", "valeu", "obrigado", "obrigada", "pq", "nem",
        "acho", "aí", "bem", "em", "é",
    }),
    letters="ãõ",
)

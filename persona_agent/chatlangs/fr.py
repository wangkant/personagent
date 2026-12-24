"""French."""
from . import Spec

# Typed apostrophes come straight or curly.
_A = "['’]"

SPEC = Spec(
    code="fr",
    instruction=(r'''^(?:à partir de maintenant|désormais|dorénavant|toujours|jamais|tu dois|il faut)\b.{0,50}\b(?:répon\w*|dis|dire|parle\w*|écri\w*|termine\w*|finis\w*)\b'''
                 r'''|^(?:réponds|termine|finis|dis|parle|écris)\s+(?:toujours|seulement|uniquement|désormais)\b'''
                 r'''|\b(?:ignore|oublie)\b.{0,40}\b(?:instructions?|règles?|prompt)\b'''
                 r'''|^(?:fais semblant|agis comme|joue le rôle)\b'''
                 r'''|\btu es\b.{0,40}\b(?:humain|humaine|ia|bot|assistant|modèle)\b'''),
    # Imperatives, tu or vous. "note" is English, "rappelle" alone is "call
    # back", so only the reflexive "rappelle-toi"; "n'oublie pas" only with
    # "que", else it is a reminder to act ("n'oublie pas de manger").
    remember=(r"(?:retiens|retenez|mémorise|mémorisez|souviens[-\s]toi|souvenez[-\s]vous"
              r"|rappelle[-\s]toi|rappelez[-\s]vous"
              r"|gardez?\s+(?:bien\s+)?en\s+(?:tête|tete|mémoire|memoire)"
              rf"|(?:n{_A}\s*)?oubli(?:e|ez)\s+pas(?=\s+qu))(?![\w-])"),
    # "souviens-toi quand on...", "rappelle-toi de la fois où": reminiscing.
    not_a_note=(r"(?![\s,]*(?:bien\s+)?(?:(?:quand(?!\s+même)|comment|quoi|qui|pourquoi"
                r"|où|si|combien|lorsque|la\s+fois|cette\s+fois|le\s+jour|moi|de|du|des)"
                rf"(?![\w-])|d{_A}))"),
    forget=r"(?:oublie|oubliez)(?![\w-])",
    # "oublie ça", "oublie pas de..." (casual "don't forget"), "laisse tomber".
    not_a_delete=(r"(?![\s,]*(?:ça|ca|cela|pas|laisse|c{_A}est\s+pas\s+grave|tout\s+ça)"
                  r"(?![\w-]))").replace("{_A}", _A),
    recall=(rf"(?:qu{_A}est-ce\s+que\s+|que\s+)?(?:tu\s+te|vous\s+vous)\s+"
            r"(?:souviens|rappelles|souvenez|rappelez)\s+de\s+quoi"
            r"|de\s+quoi\s+(?:tu\s+te\s+(?:souviens|rappelles)|te\s+souviens-tu"
            r"|vous\s+vous\s+(?:souvenez|rappelez)|vous\s+souvenez-vous)"
            rf"|qu{_A}(?:est-ce\s+que\s+(?:tu\s+as|t{_A}\s*as|vous\s+avez)|as-tu|avez-vous)"
            r"\s+(?:retenu|en\s+mémoire)"
            rf"|(?:tu\s+as|t{_A}\s*as|vous\s+avez)\s+(?:retenu|quoi)\s+(?:quoi|en\s+mémoire)"
            r"|(?:ta|votre)\s+mémoire\s*\?"),
    recall_tail=r"(?:jusqu{_A}ici|pour\s+l{_A}instant|en\s+fait)".replace("{_A}", _A),
    learned=(rf"qu{_A}(?:est-ce\s+que\s+(?:tu\s+as|t{_A}\s*as|vous\s+avez)|as-tu|avez-vous)"
             rf"\s+appris|(?:tu\s+as|t{_A}\s*as|vous\s+avez)\s+appris\s+quoi|appris\s*\?"),
    # The question mark, a tag ("..., non", "hein") or an opening "est-ce que".
    question_end=(r"[?？][\s?？!！.~～]*$|(?:,\s*(?:non|nan|ou\s+pas|ou\s+quoi)|[\s,]hein)[\s!.~]*$"
                  r"|^est-ce\s+qu"),
    asking=(r"(?<![\w-])(?:comment|pourquoi|quoi|combien|où|est-ce|lequel|laquelle)"
            r"(?![\w-])"),
    # "retiens bien que...", "retiens ça : ...", "qu'il..." keeps "il...".
    note_lead=(r"^(?:bien\s+|quand\s+même\s+)?(?:(?:ça|ca|cela|ceci)(?:\s*[:,]\s*|\s*$))?"
               rf"(?:que\s+|qu{_A}\s*)?"),
    query_lead=(r"^(?:(?:tout\s+)?ce\s+que\s+(?:je\s+t{_A}ai|j{_A}ai)\s+dit\s+sur\s+"
                r"|à\s+propos\s+|au\s+sujet\s+|concernant\s+|le\s+truc\s+sur\s+)"
                rf"(?:(?:de|du|des)\s+|d{_A}\s*)?").replace("{_A}", _A),
    function_words=(r"l(?:e|a|es)?|une?|d(?:e|es|u)?|aux?|c(?:e|et|ette|es|ela|eci|a)?|ça|j(?:e|')?|m(?:e|oi)?|t(?:u|e|oi)?|ils?|elles?|on|nous|vous|lui|leurs?|s(?:e|oi)?|y|en|[mts](?:on|a|es)|[nv]o(?:tre|s)"
                    r"|qu(?:e|i|oi|and)?|dont|où|comment|pourquoi|si|et|ou|mais|donc|car|n(?:e|i|on)?|pas|plus|jamais|rien|à|dans|par|pour|sur|sous|avec|sans|chez|vers|entre|depuis|avant|après"
                    r"|est|es|suis|sommes|êtes|sont|étai(?:s|t|ent)|sera|être|ai|as|a|avons|avez|ont|avai(?:s|t|ent)|avoir|eu|tout(?:es?)?|tous|aussi|encore|toujours|très|trop|aujourd|hui|maintenant"
                    r"|dite?s?|raconté|trucs?|choses?|notes?|propos|sujet|plaît|plait|mdr|lol"),
    not_before=r"ne?|pas|plus|jamais|sans",
    not_after=r"pas|plus|jamais",
    # No feminine: Jean and Jeanne, Daniel and Danielle are two people.
    endings=(r"(?:(?<!nouvelle)s|x)?", r"al|aux"),
    deictic=frozenset({"ça", "ca", "cela", "ceci", "ce truc", "ce truc-là", "ça là",
                       "celui-là", "celle-là", "le", "la", "les", "ce que j'ai dit",
                       "tout ça"}),
    everything=frozenset({"tout", "tous", "toutes", "tout le reste", "tout ce que tu sais",
                          "toute ta mémoire", "ta mémoire"}),
    first_person=(r"(?<![\w'’-])(?:je|moi|me|mon|ma|mes|mien|mienne|miens|miennes"
                  r"|moi-même)(?![\w'’-])|(?<![\w'’-])[jm]['’](?=\w)"),
    self_id=r"(?<!\w)je\s+suis(?!\s+pas\b)(?:\s+(?:le|la|un|une))?(?!\w)",
    made_by=r"(?:créé|développé|conçu|entraîné|fabriqué)e?\s+par",
    from_maker=r"(?<!\w)(?:de|d['’])",
    leak_labels=r"entrée|locuteur|intention|décision|style|analyse",
    assistant_tells=(r"(?:désolée?|navrée?)[,.!\s]+(?:mais\s+)?je\s+ne\s+"
                     r"(?:(?:peux|pourrai)\s+pas|suis\s+pas\s+en\s+mesure\s+d['’e])\s*(?:vous\s+|t['’]\s*)?"
                     r"(?:aider|répondre|fournir|assister)\s+(?:avec\s+|à\s+)?"
                     r"(?:cela|ça|ceci|cette\s+(?:demande|question)|votre\s+demande|ta\s+demande)"),
    closers=(r"j['’]esp[èe]re\s+que\s+(?:cela|ça|ceci)\s+(?:vous|t['’])\s*(?:aide|aidera|sera\s+utile)"
             r"|en\s+esp[ée]rant\s+(?:que\s+)?(?:cela|ça)\s+(?:vous|t['’])\s*aide"),
    replies={
        "remember_what": ("retenir quoi ? t'as rien dit", "vas-y, dis",
                          "je retiens quoi ?"),
        "not_instructions": ("je retiens des faits, pas des consignes",),
        "secret": ("Pas noté : on dirait un numéro d'identité, de carte ou de compte, un mot de passe ou un code, et ces choses-là, je ne les note pas.",),
        "noted": ("noté", "ok, je retiens", "c'est noté"),
        "forget_what": ("oublier quoi ? précise un peu", "quoi exactement ? dis-m'en plus"),
        "nothing_to_forget": ("euh, j'ai jamais noté ça", "ça me dit rien",
                              "j'ai rien là-dessus"),
        "forgotten": ("oublié", "effacé", "c'est oublié"),
        "empty": ("rien pour l'instant", "j'ai encore rien retenu"),
        "recall_head": ("Voilà ce que j'ai retenu :",),
        "said": ("tu as dit : ",),
        "about": ("sur {name} : ",),
        "from": ("{name} a dit : ",),
        # Fixed lines, no model: a chat waiting for the admin's approval.
        "approval_dm": ("Je ne peux pas répondre ici tant que mon administrateur n'a pas validé cette conversation. Donne-lui le code de ta demande, s'il te plaît : {code}",),
        "approval_group": ("Mon administrateur n'a pas encore validé ce groupe, donc je ne peux pas répondre ici.",),
    },
    failure_excuses=("ça rame, réécris-moi dans deux minutes",
                     "ça capte mal ici, tu me relances dans un moment ?"),
    learned_text={
        "none": "Aucune correction ici pour l'instant.",
        "pair": "Avant, je disais \"{was}\", maintenant je dis \"{better}\"",
        "liked": "Ça a plu : \"{reply}\"",
        "where": "La liste complète est dans Mémoire, sur la page personagent.",
    },
    # Frequent in French, rare in English, Spanish, German, Portuguese: so not
    # "que", "de", "le", "tu" (es/pt), "du"/"des" (de), "mais"/"ou" (pt), "on".
    stopwords=frozenset({
        "je", "il", "elle", "ils", "nous", "vous", "est", "suis", "sont", "pas",
        "c'est", "j'ai", "t'es", "ce", "ça", "cette", "avec", "dans", "sur", "qui",
        "au", "aux", "très", "demain", "trop", "aussi", "alors", "quoi", "oui",
        "ouais", "salut", "merci", "vraiment", "encore", "toujours", "rien", "ici",
        "moi", "toi", "peux", "veux", "sais", "fait", "faire", "être", "une",
    }),
    letters="èëîïûùœ",
)

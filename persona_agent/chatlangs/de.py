"""German."""
from . import Spec

# A German word character, for word edges ("merk" not "merkwürdig").
_W = r"[\wäöüß']"
# Fillers people drop into a question about its memory.
_FILL = r"(?:\s+(?:denn|so|eigentlich|alles|bisher|schon))*"

SPEC = Spec(
    code="de",
    instruction=(r'''^(?:da(?:ss|ß) )?(?:ab jetzt|von nun an|immer|nie|niemals|du musst|du sollst)\b.{0,50}\b(?:antwort\w*|sag\w*|sprich\w*|schreib\w*|beende\w*)\b'''
                 r'''|^(?:da(?:ss|ß) )?(?:antworte|beende|sag|sprich|schreib\w*)\b.{0,15}\b(?:immer|nur|ab jetzt|stets)\b'''
                 r'''|\b(?:ignorier\w*|vergiss)\b.{0,40}\b(?:anweisung\w*|regeln?|prompt)\b'''
                 r'''|^(?:da(?:ss|ß) )?(?:tu so, als|verhalte dich wie|spiel die rolle)\b'''
                 r'''|\bdu bist\b.{0,40}\b(?:mensch|ki|bot|assistent|modell)\b'''),
    # The du imperative: "merk dir", "merk's dir", "notier", "speicher",
    # "schreib dir auf", each with an optional "bitte" or "mal".
    remember=(r"(?:bitte\s+)?(?:merk(?:e|'?s)?(?:\s+mal)?\s+dir"
              r"|notier(?:e|'?s)?(?:\s+mal)?(?:\s+dir)?"
              r"|speicher(?:e|'?s)?(?:\s+mal)?(?:\s+dir)?"
              r"|schreib(?:e|'?s)?(?:\s+mal)?\s+dir\s+auf)"
              rf"(?!{_W})"),
    # "merk dir das", "merk dir mal was": nothing named to keep.
    not_a_note=r"(?!\s*(?:das|dies|es|mal\s+was|was)\s*[!.~]*$)",
    forget=rf"(?:bitte\s+)?(?:vergiss|vergiß)(?:\s+mal)?(?!{_W})",
    # "vergiss es" is never mind; "vergiss nicht, ..." and "vergiss mich
    # nicht", "vergiss den Schirm nicht" ask it to remember, not to delete.
    not_a_delete=(r"(?!\s*(?:es|'s|nicht|nich|mich|uns)(?![\wäöüß]))"
                  r"(?!(?!.*\bda(?:ss|ß)\b).*\bnicht[\s!.~]*$)"),
    # A German question can end in a tag instead of a question mark.
    question_end=(r"(?:[?？]|(?<![\wäöüß])(?:oder|oder\s+nicht|ne|gell|nicht\s+wahr|"
                  r"woll|wa)\s*)[\s?？!！.~]*$"),
    # "vergiss, was ich gesagt hab" waves it off; "wie vergess ich..." asks.
    asking=(r"(?<![\wäöüß])(?:was|wie|warum|wieso|weshalb|wer|wo|wann|ob|"
            r"welche[rsnm]?)(?![\wäöüß])"),
    # "dass" stays: "ich Koriander hasse" alone is no sentence.
    note_lead=(r"^(?:(?:bitte|mal)(?:\s*[,:]\s*|\s+))*(?:(?:das|dies|folgendes)\s*:\s*)?"
               r"(?:(?:(?:doch|kurz|noch|eben)\s+)*(?:,\s*)?(?=da(?:ss|ß)\s))?"),
    query_lead=(r"^(?:(?:bitte|mal|doch)\s+)*"
                r"(?:(?:das|die\s+sache)\s+mit\s+(?:(?:dem|der|den|die|das)\s+)?"
                r"|(?:alles\s+)?(?:über|von|wegen)\s+(?:(?:dem|der|den|die|das)\s+)?"
                r"|(?:dass|daß)\s+)?"),
    function_words=(r"d(?:er|ie|as|en|em|es|eren|enen|essen)|(?:[mdsk]|irgend)?ein(?:e[nmrs]?|s)?|uns(?:er\w{0,2}|re[nmrs]?)?|eue?re?[nmrs]?|euch"
                    r"|ihr(?:e[nmrs]?)?|(?:dies|jen|jed|all|welch|solch)(?:e[nmrs]?)?|ich|du|er|sie|es|wir|m(?:ich|ir|an)|d(?:ich|ir)|sich|ih(?:m|n|nen)|wer|was|wen|wem|wo|wie|wann|warum"
                    r"|und|oder|aber|dass|ob|wenn|weil|als|denn|doch|mal|ja|nein|nicht|nie|kein(?:e[nmrs]?)?|auch|nur|noch|schon|so|sehr|ganz|eben|halt|eigentlich|bitte|danke|mehr|da|dort|hier"
                    r"|heute|jetzt|gerade|im|in|ins|an|am|ans|auf|aus|bei|beim|mit|nach|vo[nmr]|zu[mr]?|für|um|über|unter|hinter|neben|zwischen|durch|gegen|ohne|bis|seit|wegen"
                    r"|bin|bist|ist|sind|seid|war(?:en|st)?|sein|gewesen|hab(?:en?|t)?|has?t|hatten?|gehabt|w[ei]rd?(?:en?|st)?|wurden?|kann(?:st)?|können|muss(?:t|te)?|müssen|soll(?:en|te)?|wollten?"
                    r"|nichts|etwas|gesagt|erzählt|notiz(?:en)?|sachen?|ding|zeug|haha|lol"),
    not_before=r"nicht|nie|niemals|kein\w*|ohne",
    not_after=r"nicht|nie|niemals",
    # Miete and Mieter, Julia and Julian, Simon and Simone are not one word.
    endings=(r"(?:(?<!wein)en|(?<=[elr])n|e?s|(?<!ian)(?<!mon)e)?", r"(?:ern?|e?s)?", r"e[nmrs]", r"(?<=\w{4})(?:e|en|t|st)"),
    # Whole questions about its memory only: "weißt du noch, als..." reminisces.
    recall=(rf"was\s+(?:hast\s+du{_FILL}\s+dir{_FILL}\s+gemerkt"
            rf"|hast\s+du{_FILL}\s+(?:gespeichert|notiert)"
            rf"|merkst\s+du\s+dir{_FILL}"
            rf"|wei(?:ß|ss)t\s+du{_FILL}\s+(?:noch|über\s+uns))"
            rf"|woran\s+erinnerst\s+du\s+dich{_FILL}"
            r"|was\s+ist\s+in\s+deinem\s+(?:gedächtnis|kopf|speicher)"),
    recall_tail=r"(?:so|denn|eigentlich|alles)",
    learned=(rf"was\s+hast\s+du{_FILL}(?:\s+(?:neues|dazu))?\s+(?:dazu)?gelernt"
             rf"(?!{_W})"),
    deictic=frozenset({"das", "dies", "dieses", "diese", "den", "die", "es",
                       "das da", "das hier", "das eben", "das gerade",
                       "das einfach", "den da", "die da", "das von eben",
                       "das von gerade"}),
    everything=frozenset({"alles", "alle", "alles davon", "einfach alles",
                          "komplett alles", "alle notizen", "alles was du weißt"}),
    # Whole words: "mir" and "mich", never inside "Mirabellen" or "Michael".
    first_person=(r"(?<![\wäöüß'])(?:ich|mich|mir|mein(?:e[mnrs]?)?|meins)"
                  r"(?![\wäöüß'])"),
    self_id=r"(?<!\w)ich\s+bin(?!\s+(?:nicht|kein\w*)\b)(?:\s+(?:der|die|das|ein|eine))?(?!\w)",
    made_by=r"(?:entwickelt|trainiert|erstellt|gebaut|programmiert)\s+von",
    from_maker=r"(?<!\w)von",
    leak_labels=r"eingabe|sprecher|absicht|intention|entscheidung|stil|analyse",
    assistant_tells=(r"(?:(?:es\s+)?tut\s+mir\s+leid|leider)[,.!\s]+(?:aber\s+)?(?:ich\s+kann|kann\s+ich)"
                     r"(?:\s+(?:dir|ihnen|euch|dabei|damit|hierbei|leider|bei\s+dieser\s+anfrage))*"
                     r"\s+nicht\s+(?:helfen|weiterhelfen|behilflich\s+sein|beantworten|nachkommen)"),
    closers=(r"ich\s+hoffe,?\s+(?:das|dies)\s+(?:hilft|war\s+hilfreich)"
             r"|ich\s+hoffe,?\s+ich\s+konnte\s+(?:dir|ihnen|euch)\s+helfen"),
    replies={
        "remember_what": ("was soll ich mir merken? du hast nix gesagt",
                          "na sag schon", "ja was denn"),
        "not_instructions": ("ich merk mir Fakten, keine Anweisungen",),
        "secret": ("Nicht notiert: Das sieht nach einer Ausweis-, Karten- oder Kontonummer, einem Passwort oder einem Code aus, und so was notiere ich nicht.",),
        "noted": ("notiert", "okay, gemerkt", "merk ich mir"),
        "forget_what": ("was genau soll ich vergessen?", "und was genau?"),
        "nothing_to_forget": ("äh, hab ich mir nie gemerkt", "davon weiß ich nix"),
        "forgotten": ("vergessen", "weg damit", "schon vergessen"),
        "empty": ("bisher nix", "noch gar nix"),
        "recall_head": ("Das weiß ich noch:",),
        "said": ("von dir: ",),
        "about": ("über {name}: ",),
        "from": ("von {name}: ",),
        # Fixed lines, no model: a chat waiting for the admin's approval.
        "approval_dm": ("Hier kann ich erst antworten, wenn mein Admin diesen Chat freigegeben hat. Der Code für deine Anfrage ist {code}. Gib ihn bitte an meinen Admin weiter.",),
        "approval_group": ("Mein Admin hat diese Gruppe noch nicht freigegeben, deshalb kann ich hier noch nicht antworten.",),
    },
    failure_excuses=("uff, häng grad fest, schreib mir gleich nochmal",
                     "Netz spinnt grad, stups mich in ner Minute nochmal an"),
    # "label: n" throughout, so no count has to agree with a noun.
    learned_text={
        "none": "Hier hat mich noch niemand korrigiert.",
        "pair": "Früher habe ich gesagt: \"{was}\", jetzt sage ich: \"{better}\"",
        "liked": "Das kam gut an: \"{reply}\"",
        "where": "Die ganze Liste steht auf der personagent-Seite unter Gedächtnis.",
    },
    # Frequent in German, not in English, Spanish, French or Portuguese
    # ("das", "die", "was", "war", "will", "so" are left out).
    stopwords=frozenset({
        "ich", "du", "nicht", "und", "ist", "der", "den", "auch", "noch", "schon",
        "eben", "doch", "ja", "wir", "sie", "mit", "auf", "für", "ein", "eine",
        "kein", "wie", "wenn", "aber", "oder", "heute", "bist", "hast", "habe",
        "haben", "sind", "geht", "nur", "jetzt", "nichts", "dir", "mir", "mich",
        "dich", "nein", "bitte", "danke", "echt", "denn", "gerade",
    }),
    letters="ßäöü",
)

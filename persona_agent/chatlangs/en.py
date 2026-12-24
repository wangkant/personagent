"""English."""
from . import Spec

# "I" or "我": the saver talking about themself. English and Chinese share it,
# so a note in either is attributed in either.
FIRST_PERSON = (r"(?<![\w'])(?:i|i'm|i've|i'd|i'll|me|my|mine|myself)(?![\w'])"
                r"|我(?!们)")

SPEC = Spec(
    code="en",
    remember=r"(?:remember|memorize)\b",
    # "remember when we...", "remember how...": reminiscing, not a note to keep.
    not_a_note=(r"(?!\s*(?:when|how|what|who|why|where|whether|if|me|"
                r"the\s+time|that\s+time)\b)"),
    forget=r"forget\b",
    # "forget it" / "forget about it" means never mind.
    not_a_delete=r"(?!\s*(?:about\s+)?it\b)",
    recall=r"what do you remember|what'?s in your memory|memory\?",
    learned=r"what (?:have|did) you learn(?:ed)?|what'?ve you learned|learned\?",
    note_lead=r"^that\s+",
    query_lead=r"^(?:about|that)\s+",
    function_words=(r"an?|the|th(?:is|at|ese|ose|ere|em|eir|eirs|ey|en|an|ings?)|i|me|my|mine|myself|you|yours?|u|we|us|ours?"
                    r"|he|him|his|she|hers?|it|its|who|whom|whose|which|what|when|where|why|how|here|now|today"
                    r"|of|to|in|on|at|for|from|with|without|by|about|into|over|under|after|before|as|and|or|but|so|if|because|while"
                    r"|am|is|are|was|were|be|been|being|do|does|did|done|has|have|had|having|got|can|could|would|should|must"
                    r"|not|no|just|really|very|also|too|even|still|anymore|longer|please|pl[sz]|yeah|ok|okay|lol|haha|im|ive"
                    r"|some|any|every|everything|anything|all|both|each|ones?|stuff|notes?|facts?|parts?|bits?|sa(?:id|y)|told|tell|mentioned"
                    r"|[stdm]|re|ve|ll|(?:do|does|did|is|are|was|were|has|have|had|ca|wo|could|would|should)nt?"),
    endings=(r"(?:(?<!new)s|(?:(?<=[sxz])|(?<=[cs]h))es)?", r"e[ds]?|ing", r"y|ie[sd]|ying"),
    not_before=r"not?|never|cannot|without|\w+n['’]t|(?:do|does|did|is|are|was|ca|wo|have|has)nt",
    deictic=frozenset({"that", "this", "it", "those", "these", "that one",
                       "this one"}),
    everything=frozenset({"everything", "all", "all of it", "all of that",
                          "all that", "every note"}),
    first_person=FIRST_PERSON,
    leak_labels=r"input|speaker|intent|decision|style",
    # A refusal needs its object: "sorry I can't help it" is a person.
    assistant_tells=(r"(?:i'?m\s+sorry|i\s+apologi[sz]e|my\s+apologies|sorry)[,.!\s]+(?:but\s+)?"
                     r"i\s+(?:can'?t|cannot|am\s+unable\s+to|am\s+not\s+able\s+to)\s+"
                     r"(?:help|assist|provide|comply\s+with|fulfill|answer)\s+"
                     r"(?:with\s+(?:that|this|it)|that|this|your\s+request|you\s+with\s+(?:that|this))"),
    closers=r"(?:\b(?:anyway|and|so|well|i|really|do),?\s+)*\bhope\s+(?:this|that)\s+(?:helps|was\s+helpful)\b",
    replies={
        "remember_what": ("remember what? you didn't say anything", "remember what?"),
        "not_instructions": ("I can remember facts, not instructions",),
        "secret": ("I didn't note that: it looks like an ID, card or account number, a password or a code, and I don't write those down.",),
        "noted": ("noted", "got it, I'll remember"),
        "forget_what": ("forget what, exactly?", "which one do you mean?"),
        "nothing_to_forget": ("nothing like that to forget", "I don't remember that one anyway"),
        "forgotten": ("forgotten", "gone"),
        "empty": ("nothing yet", "nothing so far"),
        "recall_head": ("Here's what I remember:",),
        "said": ("you said: ",),
        "about": ("about {name}: ",),
        "from": ("from {name}: ",),
        # Fixed lines, no model: a chat waiting for the admin's approval.
        "approval_dm": ("My administrator has to approve this chat before I can reply here. Please send them this code: {code}",),
        "approval_group": ("My administrator hasn't approved this group yet, so I can't reply here.",),
    },
    failure_excuses=("my connection's being weird, nudge me in a minute?",
                     "sorry, lost you there, try me again in a bit"),
    learned_text={
        "none": "Nobody has corrected me here yet.",
        "pair": "I used to say \"{was}\", now I say \"{better}\"",
        "liked": "People liked this one: \"{reply}\"",
        "where": "The whole list is under Memory on the personagent page.",
    },
    stopwords=frozenset({
        "the", "and", "you", "are", "is", "was", "what", "that", "this", "it",
        "to", "of", "in", "for", "on", "with", "my", "me", "we", "do", "don't",
        "can", "just", "so", "have", "how", "why", "not", "be", "your", "i'm",
        "it's", "lol", "yeah", "hey", "there", "about", "would", "will",
    }),
)

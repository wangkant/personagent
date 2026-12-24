"""Simplified Chinese."""
from . import Spec
from .en import FIRST_PERSON

# Both scripts, as either may be typed. 会 is not here: it is also a meeting (中午的会).
FUNCTION_WORDS = (r"(?:[也都就还還很是在和跟与與对對把被给給不没沒有要想说說讲講过過着著了吗嗎呢吧啊呀喔我你您他她它们們咱这這那个個只隻条條件块塊元一些事]"
                  r"|事情|关于|關於|有关|有關|刚才|剛才|剛剛|之前|以前)+")
NOT_BEFORE = "[不没沒别別無无未](?:是|会|會|能|想|要|敢|再|太|有)?"

SPEC = Spec(
    code="zh",
    remember=r"(?:请|請)?你?(?:帮我|幫我)?记(?:住|一下|下来|下)",
    forget=r"忘(?:了|记|掉)",
    not_a_delete=(r"(?![\s，,]*(?:它|这个|那个|這個|那個)?(?:吧|啦|算了)[\s!！。.~～]*$)"
                  r"(?!說|讲|講|说|帶|带|拿(?![铁鐵])|告訴|告诉|問|问|買|买|關(?!於)|关(?!于)|鎖|锁|交|寫|写)"),
    # Recall must be the whole message: "小夏 记忆力真好" is a compliment.
    recall=r"(?:你\s*)?(?:都\s*)?(?:记得(?:什么|啥)|记忆|有什么记忆|脑子里有啥)",
    learned=r"(?:你)?(?:学到|学会|学了)(?:了)?(?:什么|啥)",
    # Chinese drops the question mark: "记住了吗", "记下来没", "忘记我说的话了吗".
    question_end=r"(?:[?？]|[吗嗎么麼呢]|[没沒]有?)[\s?？!！。.~～]*$",
    # Judged on a forget only: "忘了带伞怎么办" asks, it does not delete.
    asking=r"怎么|怎样|咋|为什么|为啥|什么|啥|哪|多少|是不是|有没有|能不能",
    # A particle or aspect marker where the note should start: "记住了，...".
    note_lead=r"^(?:了|啊|呀|哦|喔|嘛|啦|哈|吧|呗)+(?=[\s，,。:：!！~～]|$)[\s，,。:：!！~～]*",
    recall_tail=r"呢|呀|啊|吗|嘛",
    function_words=FUNCTION_WORDS,
    not_before=NOT_BEFORE,
    deictic=frozenset({"这个", "那个", "这", "那", "这事", "那事", "这件事", "那件事",
                       "這個", "那個", "這", "這件事", "剛才那個", "剛剛那個",
                       "这条", "那条", "它", "刚才那个", "刚才的", "刚才说的"}),
    everything=frozenset({"全部", "所有", "一切", "全部的", "所有的", "所有事",
                          "全部记忆", "所有记忆"}),
    first_person=FIRST_PERSON,
    made_by=r"开发|研发|训练|打造|出品|推出|家的",
    leak_labels=r"输入|发言人|意图|决策|风格|分析|判断",
    # 不能 only with a service verb: "对不起，我不能帮你搬家" is a friend.
    assistant_tells=(r"(?:抱歉|对不起)[，,。!！\s]*(?:但是?|不过)?[，,\s]*"
                     r"我(?:无法|不能(?=回答|提供|协助|满足|回应))"
                     r"(?:回答|提供|协助|满足|回应|处理|完成|帮助|帮你|帮您)"),
    closers=r"(?:也|真心)?希望[^。！？\n]{0,8}(?:有所帮助|有帮助|帮到你|帮到您|帮得上忙)",
    replies={
        "remember_what": ("记什么？你啥也没说", "说呀，记啥", "要我记啥"),
        "not_instructions": ("我只记事，不记命令",),
        "secret": ("这条我没记，看着像证件号、银行卡号、银行账号、密码或者验证码，这些我都不记",),
        "noted": ("记下了", "好，记住了", "嗯，记上了", "收到"),
        "forget_what": ("忘掉什么？说具体点", "哪条？再说清楚点"),
        "nothing_to_forget": ("呃，没记过这个", "没印象啊", "翻了一遍，没这条"),
        "forgotten": ("忘掉了", "删了", "没了"),
        "empty": ("还没记什么", "啥也没记呢"),
        "recall_head": ("我记得这些：",),
        "said": ("你说过：",),
        "about": ("关于{name}：",),
        "from": ("{name}说的：",),
        # Fixed lines, no model: a chat waiting for the admin's approval.
        "approval_dm": ("要等我的管理员允许，我才能在这里回复\n这次的验证码是 {code}，麻烦转告我的管理员",),
        "approval_group": ("我的管理员还没允许这个群，我暂时不能在这里回复",),
    },
    failure_excuses=("网有点卡，过会儿再叫我一声",
                     "刚才断了一下，等会儿再发我一遍"),
    learned_text={
        "none": "这儿还没人纠正过我",
        "pair": "以前我说「{was}」，现在改成「{better}」",
        "liked": "这句大家觉得不错：「{reply}」",
        "where": "完整的内容在 personagent 页面的「记忆」里",
    },
)

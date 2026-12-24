# SDK des connecteurs

[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | Français | [Deutsch](README.de.md) | [Português (Brasil)](README.pt-BR.md) | [Русский](README.ru.md)

`personagent_connector.py` est le côté client du [protocole des connecteurs](../../docs/connectors.fr.md), en un seul fichier. Il signe chaque requête, refuse une URL de base non sûre et exécute la boucle de la boîte d’envoi, qui remet chaque message au plus une fois et en accuse réception. Il n’a besoin que de `httpx` : copiez le fichier à côté de votre connecteur, puis exécutez `pip install httpx`. Il n’est pas publié sous forme de paquet.

## Exemple

Ce programme est un connecteur complet pour une plateforme fictive, le terminal : chaque ligne que vous saisissez parvient au personnage sous forme de message privé, et ses réponses s’affichent. Démarrez personagent avec `personagent up`, ou avec `personagent run` pour le personnage seul, puis exécutez le programme depuis le dossier qui contient `personagent_connector.py`. Le port est `SERVER_PORT` dans le `.env` de personagent.

```python
import asyncio
import time
import uuid

from personagent_connector import Connector

BASE_URL = "http://127.0.0.1:8080"
TOKEN = ""  # CONNECTOR_TOKEN du fichier .env du dossier personagent ; vide seulement s'il l'est aussi là-bas


def show(item: dict) -> None:
    # Un vrai connecteur envoie chaque élément à la plateforme sous forme de message.
    if item.get("type") == "text":
        print("character:", item["text"])
    else:
        print("character sent:", item.get("type"))


async def deliver(delivery: dict) -> tuple[str, int]:
    # Une livraison de la boîte d'envoi : un message que le personnage envoie de
    # lui-même. Un vrai connecteur retrouve la discussion par delivery["reply_handle"].
    for item in delivery["items"]:
        show(item)
    return "sent", len(delivery["items"])


async def chat(conn: Connector) -> None:
    while True:
        try:
            text = await asyncio.to_thread(input, "> ")
        except EOFError:
            return
        if not text.strip():
            continue
        answer = await conn.send_event({
            "platform": "console",
            "conversation_type": "dm",
            "sender_id": "me",
            "sender_name": "Me",
            "bot_id": "bot",
            "message_id": uuid.uuid4().hex,
            "sent_at": int(time.time()),
            "addressed": True,
            "segments": [{"type": "text", "text": text}],
            "reply_handle": "me",
            "capabilities": ["outbox"],
        })
        for item in answer["replies"]:
            show(item)
        if not answer["owned"]:
            print("(personagent did not take this message)")


async def main() -> None:
    conn = Connector(BASE_URL, TOKEN, connector_id="console-1")
    outbox = asyncio.create_task(conn.run_outbox(deliver))
    try:
        await chat(conn)
    finally:
        outbox.cancel()
        await conn.aclose()


try:
    asyncio.run(main())
except KeyboardInterrupt:
    pass
```

`deliver` renvoie `(status, sent_items)`, où status vaut `sent`, `partial`, `failed`, `refused` ou `unsupported`, comme dans le tableau des statuts du protocole. Lorsque seuls certains éléments ont été envoyés, renvoyez `("partial", n)`. La boucle confirme chaque envoi à la requête suivante, n’en envoie aucun deux fois et signale comme `expired` un envoi dont le délai s’est écoulé avant l’appel de `deliver`.

## Erreurs

`send_event` remet les événements d’une discussion dans l’ordre des appels. Tant que personagent est injoignable, comme pendant un redémarrage, il renvoie l’événement pendant dix minutes au maximum (`resend_s`).

`send_event` lève `httpx.HTTPStatusError` pour un statut d’erreur. `error_code(exc.response)` renvoie le `code` stable de personagent, comme `invalid_schema` ou `invalid_envelope` ; le [tableau des erreurs](../../docs/connectors.fr.md#erreurs) les explique tous. `run_outbox` ne lève jamais d’exception pour une requête refusée : il inscrit le statut et le code dans le journal, puis réessaie après une pause qui s’allonge jusqu’à une minute ; après un `404`, il attend dix minutes.

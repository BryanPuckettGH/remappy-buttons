"""What the page on the phone says, see pages.py. It speaks the language of the phone.
The screens on the handheld have their own words, in src/strings."""

EN = {
    "handheld": "handheld",
    "thanks": "Thank you for helping!",
    "sees": "This is what the app sees on your {d}. There is no name, serial number or address in it. Have a look below.",
    "step1": "Press the button. It copies the report and opens a form on GitHub.",
    "step2": "Paste the report there and say what worked.",
    "step3": "Send it. You need a GitHub account, it is free.",
    "copy": "Copy and open the form", "report": "The report",
    "copied": "Copied. Now paste it into the form.",
    "by_hand": "Copying did not work here. Select the text below and copy it by hand.",
}
ES = {
    "handheld": "consola",
    "thanks": "¡Gracias por ayudar!",
    "sees": "Esto es lo que la aplicación ve en tu {d}. No hay nombres, números de serie ni direcciones. Échale un vistazo aquí abajo.",
    "step1": "Pulsa el botón. Copia el informe y abre un formulario en GitHub.",
    "step2": "Pega allí el informe y di qué ha funcionado. Puedes escribir en español.",
    "step3": "Envíalo. Hace falta una cuenta de GitHub, es gratis.",
    "copy": "Copiar y abrir el formulario", "report": "El informe",
    "copied": "Copiado. Ahora pégalo en el formulario.",
    "by_hand": "Aquí no se ha podido copiar. Selecciona el texto de abajo y cópialo a mano.",
}
DE = {
    "handheld": "Gerät",
    "thanks": "Danke, dass du hilfst!",
    "sees": "Das sieht die App auf dem {d}. Es steht kein Name, keine Seriennummer und keine Adresse darin. Schau es dir unten an.",
    "step1": "Drück den Knopf. Er kopiert den Bericht und öffnet ein Formular auf GitHub.",
    "step2": "Füg den Bericht dort ein und schreib, was geklappt hat. Gern auch auf Deutsch.",
    "step3": "Schick es ab. Du brauchst ein Konto bei GitHub, es ist kostenlos.",
    "copy": "Kopieren und Formular öffnen", "report": "Der Bericht",
    "copied": "Kopiert. Füg ihn jetzt in das Formular ein.",
    "by_hand": "Das Kopieren ging hier nicht. Markier den Text unten und kopier ihn von Hand.",
}
FR = {
    "handheld": "console",
    "thanks": "Merci pour ton aide !",
    "sees": "Voici ce que l'application voit sur ta {d}. Il n'y a ni nom, ni numéro de série, ni adresse. Jette un œil plus bas.",
    "step1": "Appuie sur le bouton. Il copie le rapport et ouvre un formulaire sur GitHub.",
    "step2": "Colle le rapport là-bas et dis ce qui a marché. Tu peux écrire en français.",
    "step3": "Envoie-le. Il faut un compte GitHub, c'est gratuit.",
    "copy": "Copier et ouvrir le formulaire", "report": "Le rapport",
    "copied": "Copié. Colle-le maintenant dans le formulaire.",
    "by_hand": "Impossible de copier ici. Sélectionne le texte plus bas et copie-le à la main.",
}
PT = {
    "handheld": "console",
    "thanks": "Obrigado por ajudar!",
    "sees": "Isto é o que o app vê no seu {d}. Não há nome, número de série nem endereço. Dê uma olhada abaixo.",
    "step1": "Aperte o botão. Ele copia o relatório e abre um formulário no GitHub.",
    "step2": "Cole o relatório lá e diga o que funcionou. Pode escrever em português.",
    "step3": "Envie. É preciso ter uma conta no GitHub, é grátis.",
    "copy": "Copiar e abrir o formulário", "report": "O relatório",
    "copied": "Copiado. Agora cole no formulário.",
    "by_hand": "Não deu para copiar aqui. Selecione o texto abaixo e copie à mão.",
}
ZH = {
    "handheld": "掌机",
    "thanks": "谢谢你的帮助！",
    "sees": "这是应用在你的 {d} 上看到的内容。里面没有姓名、序列号或地址。你可以在下面查看。",
    "step1": "按下按钮。它会复制报告，并打开 GitHub 上的表单。",
    "step2": "把报告粘贴进去，再写下哪些好用。可以用中文写。",
    "step3": "发送。需要一个 GitHub 账号，免费注册。",
    "copy": "复制并打开表单", "report": "报告",
    "copied": "已复制。现在把它粘贴到表单里。",
    "by_hand": "这里复制不了。请选中下面的文字，手动复制。",
}
LANGUAGES = {"en": EN, "es": ES, "de": DE, "fr": FR, "pt": PT, "zh": ZH}


def pick(accept):
    """The first language we know from what a browser asks for, such as "es-MX,es;q=0.9,en;q=0.8"."""
    for wish in (accept or "").lower().split(","):
        tag = wish.split(";")[0].strip()
        name = tag.split("-")[0]
        # Taiwan and Hong Kong write other characters than the ones we have.
        if name in LANGUAGES and not (name == "zh" and any(p in tag for p in ("hant", "tw", "hk", "mo"))):
            return name
    return "en"


def speak(language, device):
    words = LANGUAGES[language]
    if language == "fr" and (device or "").startswith("Steam Deck"):       # it is "le Steam Deck", but "la Legion Go"
        device = f"console {device}"
    return {k: v.replace("{d}", device or words["handheld"]) for k, v in words.items()}

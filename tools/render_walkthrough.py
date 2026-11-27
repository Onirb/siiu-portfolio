"""Render the captioned SIIU walkthrough from the public demo fixtures."""

import argparse
import json
import subprocess
from functools import cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
W, H, FPS = 1280, 720, 24
TOTAL = 35
BG, PANEL, LINE = "#101719", "#182125", "#354549"
TEXT, MUTED, MINT, AMBER = "#edf2eb", "#b0c0b9", "#91e5ce", "#f3cb87"


def render(output, regular, bold):
    fixtures = json.loads((ROOT / "demo-data.json").read_text(encoding="utf-8"))
    sample = fixtures["scenarios"]["brazildnit"]
    photo = Image.open(ROOT / sample["image"]).convert("RGB")
    left, top, width, height = 56, 178, 728, 455
    road = photo.resize((width, height), Image.Resampling.LANCZOS)

    @cache
    def font(size, strong):
        return ImageFont.truetype(bold if strong else regular, size)

    def frame(t):
        image = Image.new("RGB", (W, H), BG)
        draw = ImageDraw.Draw(image)

        def text(x, y, value, size=22, color=TEXT, strong=False):
            draw.text((x, y), value, font=font(size, strong), fill=color, anchor="lt")

        def card(bounds):
            draw.rounded_rectangle(bounds, radius=13, fill=PANEL, outline=LINE, width=2)

        def caption(value):
            text(56, 653, value, 18, MUTED)

        text(56, 34, "SIIU  /  INSPEÇÃO RODOVIÁRIA", 20, AMBER, True)
        draw.rectangle((56, 692, W - 56, 696), fill=LINE)
        draw.rectangle((56, 692, 56 + int((W - 112) * t / TOTAL), 696), fill=MINT)

        if t < 20:
            if t < 5:
                title, eyebrow = "Da foto à inspeção", "ABRA A DEMONSTRAÇÃO"
                lines = ["Uma foto real de rodovia.", "Um resultado registrado", "pelo detector de buracos."]
            elif t < 12:
                title, eyebrow = "Execute o exemplo", "CENÁRIO"
                lines = ["Foto real · BrazilDNIT", "Clique em  Executar inspeção."]
            else:
                title, eyebrow = "Confira a detecção", "RESULTADO REGISTRADO"
                lines = ["1 caixa de buraco", "Confiança de 59,6%", "Limiar usado: 0,25"]
            text(56, 86, title, 55, strong=True)
            image.paste(road, (left, top))
            card((812, 178, 1224, 633))
            text(838, 207, eyebrow, 18, AMBER, True)
            for i, line in enumerate(lines):
                text(838, 250 + i * 39, line, 24, strong=i == 0)
            if 5 <= t < 12:
                progress = min(3, int(max(0, t - 6) // 1.3))
                for i, name in enumerate(["Receber imagem", "Anonimizar", "Enfileirar", "Detectar e auditar"]):
                    color = MINT if i <= progress else MUTED
                    draw.ellipse((839, 362+i*48, 853, 376+i*48), fill=color)
                    text(869, 356+i*48, name, 22, color)
            if t >= 12:
                x1, y1, x2, y2 = sample["detections"][0]["bbox"]
                x1, x2 = [left + int(x * width / photo.width) for x in (x1, x2)]
                y1, y2 = [top + int(y * height / photo.height) for y in (y1, y2)]
                draw.rectangle((x1, y1, x2, y2), outline=MINT, width=4)
                draw.rectangle((x1, y1-28, x1+162, y1), fill=MINT)
                text(x1+7, y1-24, "Buraco · 59,6%", 17, BG, True)
                text(838, 414, "Abra “Ver resposta e procedência”", 20, MINT, True)
                text(838, 452, "para consultar a caixa no JSON.", 20, MUTED)
            caption("Foto: DNIT / Passos et al., BrazilDNIT v4 · CC BY 4.0. Etapas reproduzidas na página.")
            return image

        if t < 30:
            text(56, 86, "Compare os modelos", 55, strong=True)
            card((56, 180, 1224, 635))
            metric = 0 if t < 26 else 3
            text(82, 204, ("mAP50" if metric == 0 else "Recall") + "  /  MEDIÇÕES REAIS", 24, AMBER, True)
            text(815, 206, "Baseline", 18, MINT, True)
            text(970, 206, "Track BR v1", 18, AMBER, True)
            for i, row in enumerate(fixtures["metrics"]):
                y = 260 + i * 121
                text(82, y, row["name"], 22, strong=True)
                for offset, key, color in [(0, "baseline", MINT), (1, "track", AMBER)]:
                    yy = y + 38 + offset * 30
                    value = row[key][metric]
                    draw.rounded_rectangle((320, yy, 1060, yy+12), radius=6, fill=LINE)
                    draw.rounded_rectangle((320, yy, 320+int(value*740), yy+12), radius=6, fill=color)
                    text(1080, yy-5, f"{value:.3f}".replace(".", ","), 18, color, True)
            caption("Use os filtros do site. O ganho no BrazilDNIT não se repetiu no RDD2022 e no RTK.")
            return image

        text(56, 108, "Experimente os outros cenários", 51, strong=True)
        card((56, 211, 1224, 532))
        text(82, 245, "Placa fictícia · Via sem danos · Falha de anonimização", 30, MINT, True)
        text(82, 315, "onirb.github.io/siiu-portfolio/", 34, strong=True)
        text(82, 404, "Imagem: Passos et al. (2020), DNIT, BrazilDNIT v4 · CC BY 4.0", 22, MUTED)
        text(82, 451, "https://doi.org/10.17632/t576ydh9v8.4", 22, MUTED)
        caption("Foto reencodificada. A caixa e os rótulos foram sobrepostos na demonstração.")
        return image

    args = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-n", "-f", "rawvideo",
            "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0",
            "-c:v", "libx264", "-preset", "fast", "-crf", "23", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(output)]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder:
        assert encoder.stdin is not None
        for n in range(TOTAL * FPS):
            encoder.stdin.write(frame(n / FPS).tobytes())
        encoder.stdin.close()
        if encoder.wait() != 0:
            raise RuntimeError("FFmpeg could not encode the walkthrough")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--regular", default="C:/Windows/Fonts/segoeui.ttf")
    parser.add_argument("--bold", default="C:/Windows/Fonts/segoeuib.ttf")
    parser.add_argument("--output", type=Path, default=ROOT / "assets/siiu-demonstracao.mp4")
    options = parser.parse_args()
    render(options.output, options.regular, options.bold)

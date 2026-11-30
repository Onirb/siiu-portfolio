# SIIU · Inspeção rodoviária

Edição de portfólio do Sistema Inteligente de Inspeção Urbana. O protótipo
detecta buracos em imagens de vias e produz um resultado consultável depois
de anonimizar a imagem de entrada.

## Demonstração

[Abrir a demonstração no navegador](https://onirb.github.io/siiu-portfolio/)
· [Assistir ao vídeo de 35 segundos](https://onirb.github.io/siiu-portfolio/#video)
· [Baixar o MP4](https://onirb.github.io/siiu-portfolio/assets/siiu-demonstracao.mp4)

A interface inclui uma foto real de rodovia do BrazilDNIT com a reprodução
de uma predição registrada do baseline. Os três cenários sintéticos mostram
anonimização e detecção, lista vazia e falha de anonimização (HTTP 503 antes
da fila). Abra o painel de procedência para conferir o JSON. O navegador
reproduz as etapas e os resultados previamente preparados.

Os gráficos usam os resultados medidos no protótipo. Selecione mAP50,
mAP50–95, precisão ou recall para comparar o baseline com o Track BR v1.
O segundo gráfico mostra os erros por conjunto no limiar fixo de 0,25.
No BrazilDNIT, o mAP50 passou de 0,310 para 0,451. No RDD2022 e no RTK, o
Track BR v1 perdeu desempenho. Consulte as [evidências e fontes](EVIDENCIAS.md).

## Prévia animada da inspeção

![Prévia animada da inspeção](assets/siiu-inspecao-demo.gif)

Trecho do vídeo de demonstração. A caixa na imagem reproduz uma detecção previamente registrada. A fotografia BrazilDNIT é de Passos et al. (2020), fornecida pelo DNIT sob CC BY 4.0, com sobreposição de caixa e texto. Consulte o [aviso de autoria](NOTICE).

## Rodar localmente

Requer Python 3.10 ou superior. Na raiz desta edição:

```sh
python server.py
```

Abra [a demonstração local](http://127.0.0.1:8766). A interface simula o fluxo no
navegador. O servidor disponibiliza também uma API em memória para experimentar
o contrato HTTP separadamente. Ele recebe apenas o nome do cenário.

Em outra janela do PowerShell, execute o exemplo com a predição registrada:

```powershell
$job = Invoke-RestMethod http://127.0.0.1:8766/api/inspections -Method Post `
  -ContentType 'application/json' -Body '{"scenario":"brazildnit"}'
Invoke-RestMethod ("http://127.0.0.1:8766" + $job.status_url) | ConvertTo-Json -Depth 8
```

Repita a consulta até `finished`. Os valores `buraco`, `controle` e
`falha` exercitam os cenários sintéticos.

```sh
python -m unittest -v
```

## O que foi validado no protótipo

No stack de desenvolvimento, FastAPI entregou JPEGs anonimizados ao worker
via Redis/RQ. O worker executou o YOLO em CPU, gravou o objeto no MinIO e
disponibilizou o resultado para consulta. Quatro uploads de teste concluíram,
incluindo as duas placas sintéticas e uma foto de rodovia em que o baseline
retornou uma detecção. A cobertura do desfoque em placas reais ainda precisa
ser medida. Consulte [método, amostras e resultados](EVIDENCIAS.md).

A edição de portfólio contém código demonstrativo independente, ilustrações
geradas por Canvas, uma amostra fotográfica creditada, um vídeo e estatísticas
agregadas. O stack com inferência real, os pesos e os conjuntos completos
permanecem no projeto de desenvolvimento ou em suas fontes originais.

## Licença

O código e os materiais originais desta edição estão sob
[PolyForm Noncommercial 1.0.0](LICENSE), com o [aviso de autoria](NOTICE).
Consulte os fins e as organizações expressamente contemplados pelo texto da
licença. Ferramentas, modelos, datasets e publicações citados conservam seus
próprios termos. A fotografia BrazilDNIT é uma exceção explícita e permanece
sob CC BY 4.0, inclusive quando mostrada no vídeo.

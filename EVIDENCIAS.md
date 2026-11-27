# Evidências da demonstração

## Fotografia e resultado de exemplo

A interface reproduz a saída de um teste local sobre a imagem BrazilDNIT v4
`916335_RS_290_290RS294095_15126_RAW.jpg`, da partição de treino do Track BR.
O modelo executado foi o baseline RDD2022. Ele retornou uma caixa
XYXY `[349, 299, 397, 327]`, confiança 0,596021, no limiar 0,25. A imagem
original tem 1024 × 640 pixels. O exemplo ilustra o resultado de uma imagem
e não compõe a avaliação quantitativa. A foto foi reencodificada para a demo.
Consulte o [crédito e a licença da imagem](NOTICE).

## Inspeção em Docker

Verificação executada em 26/11/2026 no protótipo privado. A API, o Redis, o
worker CPU e o MinIO foram executados em contêineres. Os quatro uploads
retornaram HTTP 202 e chegaram a `finished`. O SHA-256 do objeto armazenado
conferiu com o registro de auditoria em todos os casos. A suíte do protótipo
teve 44 testes aprovados.

| Entrada | Placas desfocadas | Detecções do baseline |
| --- | ---: | ---: |
| Controle sintético sem placa | 0 | 0 |
| Placa sintética no padrão antigo | 1 | 0 |
| Placa sintética no padrão Mercosul | 1 | 0 |
| Foto de rodovia da auditoria local | 0 | 1 |

Testes automatizados cobriram também a rejeição HTTP 503 antes da fila quando
o detector de placas falha ou devolve tensor inválido. Os exemplos sintéticos
verificam o fluxo. A taxa de placas reais que escapam ao desfoque segue sem medição.

## Avaliação de detecção

O baseline é uma reconstrução YOLOv8n, uma classe (buraco, D40), treinada no
RDD2022. O Track BR v1 é um fine-tuning experimental sobre uma partição
reservada do BrazilDNIT. O conjunto de auditoria BrazilDNIT foi separado em
blocos espaciais e excluído do ajuste. O RTK foi usado apenas como avaliação
externa. A tabela reproduz os resultados arredondados do relatório experimental.

| Conjunto | Modelo | Precisão | Recall | mAP50 | mAP50–95 |
| --- | --- | ---: | ---: | ---: | ---: |
| RDD2022 teste | Baseline | 0,551 | 0,527 | 0,528 | 0,214 |
| RDD2022 teste | Track BR v1 | 0,326 | 0,126 | 0,092 | 0,027 |
| BrazilDNIT audit | Baseline | 0,479 | 0,333 | 0,310 | 0,161 |
| BrazilDNIT audit | Track BR v1 | 0,617 | 0,444 | 0,451 | 0,232 |
| RTK audit | Baseline | 0,378 | 0,143 | 0,151 | 0,062 |
| RTK audit | Track BR v1 | 0,103 | 0,036 | 0,013 | 0,007 |

A amostra RDD2022 tem 369 imagens e 673 caixas D40. A auditoria BrazilDNIT
tem 447 imagens e 342 instâncias. A auditoria RTK tem 140 imagens e 28
instâncias. As partições, condições de captura e convenções de anotação
variam entre os conjuntos.

### Operação no limiar fixo de confiança de 0,25

| Conjunto | Modelo | TP | FP | FN | F1 |
| --- | --- | ---: | ---: | ---: | ---: |
| BrazilDNIT | Baseline | 122 | 165 | 220 | 0,388 |
| BrazilDNIT | Track BR v1 | 150 | 91 | 192 | 0,515 |
| RTK | Baseline | 4 | 24 | 24 | 0,143 |
| RTK | Track BR v1 | 0 | 4 | 28 | 0,000 |

As contagens do diagnóstico usam correspondência entre caixas em IoU 0,5.
O ganho no BrazilDNIT coexistiu com regressão nas outras duas avaliações.
O Track BR v1 permaneceu experimental.

## Fontes

- [RDD2022, publicação do conjunto](https://doi.org/10.6084/m9.figshare.21431547)
- [BrazilDNIT, página dos autores](https://biankatpas.github.io/Cracks-and-Potholes-in-Road-Images-Dataset/)
- [RTK, publicação do conjunto](https://data.mendeley.com/datasets/hssswvmjwf/1)
- [Licenciamento do Ultralytics](https://www.ultralytics.com/license)
- [ONNX usado como candidato no protótipo privado](https://huggingface.co/joker5914/yolov8n-license-plate)

As métricas vêm dos relatórios internos de avaliação do SIIU. As fontes
externas identificam os dados e componentes, sem atribuir a seus autores
os resultados reportados pelo projeto.

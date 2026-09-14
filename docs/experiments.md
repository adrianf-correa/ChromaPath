# Registro de experimentos

Este documento reúne observações feitas durante o desenvolvimento do ChromaPath.
Ele não descreve garantias do programa: os números representam checkpoints do
MVP e podem mudar conforme o pipeline evolui.

As imagens citadas são mantidas apenas no ambiente local porque nem todas
possuem licença de redistribuição.

## Objetivo dos casos de teste

Cada imagem foi escolhida para revelar um tipo diferente de problema:

| Caso | Problema observado | O que avaliamos |
| --- | --- | --- |
| Vaca | Muitos tons quase iguais e regiões quase pretas | Redução de ruído, cores e artefatos sem destruir contornos |
| Logo Perflex | Logotipo com poucos pixels de altura | Quinas, curvas, diagonais, pontas e traços finos |
| Cubo mágico | Transparência, bordas externas e gradientes | Limpeza de franjas sem simplificar excessivamente as faces |
| Mickey | Muitas cores e uma franja externa totalmente opaca | Remoção adaptativa de fragmentos e preservação dos contornos |
| Robô limpo/ruidoso | Mesmo desenho com resíduos controlados | Remoção de pequenas regiões sem apagar detalhes legítimos |
| Detalhes separados | Três símbolos legítimos e ruído aleatório | Proteção de padrões pequenos afastados do objeto principal |
| Detalhe único | Uma estrela irregular e ruído aleatório | Proteção contextual sem depender de repetição |

## Linha de base do comparador

Em 4 de setembro de 2026, os quatro casos foram processados pelo comparador. A
baseline utiliza a imagem original diretamente na integração com o VTracer, sem
o pré-processamento e a simplificação final de cores do ChromaPath.

| Caso | Baseline: caminhos / cores / tamanho | ChromaPath: caminhos / cores / tamanho | Redução de caminhos | Redução de cores |
| --- | --- | --- | ---: | ---: |
| Vaca | 55 / 47 / 104,1 KB | 43 / 8 / 101,9 KB | 21,8% | 83,0% |
| Logo Perflex | 11 / 10 / 7,6 KB | 11 / 4 / 7,6 KB | 0% | 60,0% |
| Cubo mágico | 424 / 173 / 786,1 KB | 29 / 5 / 138,1 KB | 93,2% | 97,1% |
| Mickey | 131 / 126 / 145,3 KB | 31 / 7 / 84,2 KB | 76,3% | 94,4% |

Menos caminhos e cores normalmente tornam o SVG mais compacto e editável, mas
esses números não comprovam sozinhos uma melhora visual. Toda alteração do
pipeline deve combinar as métricas com a inspeção dos contornos e detalhes.

## Primeira tolerância adaptativa

O limite único de Delta E 8 foi substituído por uma escolha conservadora. O
algoritmo simula tolerâncias de 1 a 12 e procura o início do patamar de cores que
contém a referência já validada. As escolhas foram:

| Caso | Delta E escolhido |
| --- | ---: |
| Cubo mágico | 1 |
| Logo Perflex | 7 |
| Mickey | 7 |
| Vaca | 8 |

Os quatro SVGs adaptativos ficaram idênticos byte por byte aos resultados
anteriormente aprovados com Delta E 8. Isso confirma a ausência de regressão
neste conjunto e permite usar a menor tolerância que preserva a paleta validada.
A referência 8 ainda funciona como uma proteção interna; novos casos serão
necessários para tornar a decisão progressivamente menos dependente dela.

## Vaca

A primeira passagem de pré-processamento reduziu o SVG de 109 para 46 caminhos
e de 100 para 42 cores de preenchimento. O tamanho passou de 137.364 para cerca
de 109.675 bytes.

A normalização protegida das regiões quase pretas reduziu 636 cores interiores
para uma representante predominante. Depois dessa etapa, o SVG ficou com 43
caminhos e 39 cores antes da simplificação final dos preenchimentos. A inspeção
visual também mostrou contornos mais regulares nos olhos e removeu uma pequena
fresta rosa próxima de uma região preta.

Esse caso mostrou que a limpeza de cores deve distinguir interior e borda. Uma
substituição global dos tons escuros corrigiria o preto, mas poderia deformar os
limites das formas.

## Logo Perflex

O pré-processamento de cores não mudou a quantidade de caminhos: tanto a versão
direta quanto a pré-processada produziram 11. Mesmo assim, ambas perderam
qualidade geométrica por causa da baixa resolução da imagem.

Uma ampliação com interpolação Lanczos foi testada e rejeitada. Ela criou 208
caminhos e 158 cores, realçando o antialiasing em vez de reconstruir as formas.

Em seguida, somente o limite de detecção de cantos do VTracer foi alterado de 60
para 45 graus. Essa variação preservou os 11 caminhos, melhorou visualmente as
quinas e reduziu o arquivo de 9.703 para 7.756 bytes. O experimento ajudou a
separar dois problemas diferentes: simplificação de cores e reconstrução de
geometria.

## Cubo mágico

O filtro bilateral foi dispensado automaticamente para preservar os gradientes.
A remoção de 6.867 pixels com alfa entre 1 e 31 limpou a franja externa. Nesse
checkpoint, o SVG passou de 397 para 29 caminhos, de 168 para 12 cores e de
298.725 para 141.429 bytes. O pós-processamento reduziu a paleta final para cinco
cores e preservou um segundo azul perceptualmente diferente.

O caso mostrou que pequenas variações em um gradiente não devem gerar dezenas
de cores, mas diferenças amplas ainda podem representar tons relevantes.

## Mickey

Essa imagem possui várias cores, detalhes finos e uma franja externa formada por
pixels totalmente opacos. Como não havia semitransparência para orientar a
limpeza, o pipeline escolheu uma remoção mínima de regiões mais forte. O SVG foi
reduzido de 135 para 31 caminhos.

A normalização dos preenchimentos muito escuros também removeu tons marrons que
apareciam nos contornos. Esse resultado motivou uma regra distinta para imagens
transparentes grandes, com muitas cores exatas e bordas opacas fragmentadas.

## Robô limpo e ruidoso

Um mascote original foi gerado em duas versões: uma limpa e outra com pequenos
fragmentos isolados e saliências encostadas à silhueta. A baseline da versão
ruidosa produziu 56 caminhos e 54 cores, contra 19 caminhos e 19 cores na
versão limpa.

Quando as bordas comprovam a existência de um fundo opaco uniforme, o pipeline
agora localiza componentes minúsculos afastados do objeto principal. Se pelo
menos oito deles forem removidos, a limpeza mínima do VTracer passa de 4 para
32 pixels e uma abertura morfológica limitada atua somente na silhueta externa.

No caso ruidoso, foram removidos 23 fragmentos isolados, com 3.301 pixels, e
seis saliências do contorno, com 226 pixels. As duas versões terminaram com 17
caminhos, cinco cores e Delta E adaptativo 4. A versão limpa não teve nenhum
pixel removido pela nova regra. A inspeção visual ainda encontrou dois pequenos
degraus na parte superior; eles foram aceitos como limitação conhecida, pois
aumentar a agressividade colocaria curvas legítimas em risco.

## Detalhes legítimos separados

Uma segunda amostra determinística adicionou três losangos amarelos pequenos,
alinhados e separados do objeto principal. A primeira execução removeu os três
como se fossem ruído, mostrando que proximidade com o objeto não basta para
reconhecer detalhes relevantes.

A proteção passou a considerar repetição de cor e tamanho, proximidade entre os
componentes, alinhamento e regularidade do espaçamento. Na versão ruidosa, 14
fragmentos aleatórios e 222 pixels foram removidos, enquanto os três losangos
foram preservados. O limite do VTracer permaneceu em 4 pixels para não apagar os
detalhes protegidos. As versões limpa e ruidosa terminaram com 11 caminhos,
cinco cores e arquivos SVG idênticos byte por byte.

## Detalhe único e irregular

Uma terceira amostra determinística substituiu o padrão repetido por uma única
estrela coral separada do emblema. Na primeira execução, a estrela sobreviveu à
limpeza raster, mas foi apagada quando a detecção de ruído elevou a limpeza do
VTracer para 32 pixels.

O pipeline passou a proteger componentes de tamanho limitado que tenham forma
irregular, estejam dentro da zona visual expandida do objeto principal e
reutilizem uma de suas cores dominantes. A presença dessa evidência mantém a
limpeza do VTracer em quatro pixels. Com a regra, a versão ruidosa removeu 14
fragmentos e 222 pixels, preservou a estrela e produziu um SVG idêntico byte por
byte ao da versão limpa: nove caminhos, quatro cores e Delta E 1.

## Heurísticas atuais

Os valores abaixo são provisórios e existem para que possamos testar hipóteses:

- uma imagem é considerada predominantemente chapada quando pelo menos 85% dos
  pares de pixels vizinhos são idênticos;
- 97% de vizinhos perceptualmente próximos ajudam a distinguir ruído local de
  transições relevantes;
- a franja de transparência só é removida quando pelo menos 95% dos pixels
  visíveis são quase opacos;
- resíduos com alfa de 1 a 31 podem ser descartados quando o perfil de
  transparência permite;
- a simplificação dos preenchimentos do SVG utiliza provisoriamente Delta E 8;
- a limpeza mínima padrão do VTracer é de 4 pixels e pode passar para 16 em
  imagens grandes com uma franja opaca muito fragmentada ou para 32 quando a
  análise de fundo uniforme comprova a presença de vários resíduos isolados;
- a limpeza de saliências externas só é ativada após essa comprovação de ruído,
  com escala proporcional à resolução e limite máximo de 21 pixels.
- três ou mais regiões pequenas, próximas, alinhadas e semelhantes em cor,
  tamanho e espaçamento são protegidas como um padrão intencional; quando essa
  proteção é usada, a limpeza mínima do VTracer permanece em 4 pixels.
- um detalhe pequeno único também pode ser protegido quando sua forma é
  irregular, sua posição pertence à zona visual do objeto e sua cor aparece
  entre as cores dominantes da composição.

Esses números não são configurações solicitadas ao usuário. Eles são decisões
internas que deverão se tornar mais adaptativas conforme novos casos forem
avaliados.

## Aprendizados até aqui

- Reduzir cores e melhorar caminhos são problemas relacionados, mas diferentes.
- Aumentar a resolução não recupera automaticamente a geometria original.
- Transparência baixa e franjas totalmente opacas exigem estratégias distintas.
- Uma mesma regra não deve ser calibrada para funcionar em apenas uma imagem.
- Métricas ajudam a comparar resultados, mas a inspeção visual continua
  necessária durante esta fase do projeto.

## 08/09/2026 — geometria: complexidade não basta

### Hipótese e controle

Aumentar o comprimento dos segmentos ou o ângulo de união das curvas poderia
reduzir complexidade sem prejudicar o desenho. Um ensaio anterior já sugeria
redução de bytes, mas não tinha referência geométrica suficiente para decisão.

Antes de qualquer alteração, o Git estava limpo em `5d57204`; os 25 testes
passaram. O comparador existente rodou sobre os seis arquivos locais e os seis
arquivos públicos, salvando 36 SVGs e seus hashes em
`outputs/geometry-baseline-20260908/`. Nenhum arquivo aprovado foi sobrescrito.

Foi criado um [ensaio reproduzível](geometry.md) com quatro cenas originais,
três resoluções e duas fases subpixel: 24 entradas, seis ajustes, 144 saídas.
Cada alternativa modifica somente um parâmetro. A referência é o desenho SVG
original renderizado, não a saída de outro vetorizador. Foram mantidos backend
0.6.15, modo spline/stacked, precisão de cor 5 e o processamento adaptativo atual.

Parâmetros da versão instalada foram conferidos no stub do pacote e na
[documentação da versão Python 0.6.15](https://pypi.org/project/vtracer/0.6.15/):

| Parâmetro | Referência do ensaio | Avaliação nesta sessão |
| --- | --- | --- |
| `corner_threshold` | 45 (decisão anterior do projeto) | Alternativa 60 |
| `length_threshold` | 4, padrão do backend | Alternativas 6, 8, 10 |
| `splice_threshold` | 45, padrão do backend | Alternativa 60 |
| `max_iterations` | Padrão 10 | Mantido; sem evidência para mudar |
| `path_precision` | Padrão 8 | Mantido; reduzir casas não resolve forma |
| `mode` / `hierarchical` | spline / stacked | Mantidos para isolar o experimento |

Não foram utilizados parâmetros da API nova nem feita migração para VTracer 1.0.

### Medição e resultado

Relatório válido: `outputs/geometry/20260908-final/report.json` (renderização
a 4×). A rodada inicial `20260908-length-sweep` foi descartada porque um
classificador por cor pura confundia antialias azul/branco com coral. Esse
defeito da ferramenta foi corrigido e ganhou teste; não houve alteração no
quantizador de produção. A rodada `20260908-coverage-sweep` antecedeu a adição
da métrica separada de silhueta; use `20260908-final` como referência completa.

| Ajuste | Segmentos totais | Área divergente média (% da imagem) |
| --- | ---: | ---: |
| Atual | 1186 | 0,9865 |
| Comprimento 6 | 1038 | 0,9452 |
| Comprimento 8 | 932 | 0,9134 |
| Comprimento 10 | 880 | 0,8942 |
| Quina 60 | 1229 | 0,9972 |
| União 60 | 1127 | 0,9788 |

Comprimento 10 reduziu segmentos em **25,8%**, com melhora média de área.
Isso não constitui uma melhora universal:

- `arcs-192-phase0`: área divergente caiu de 328,94 para 161,31 px², com
  39 → 31 segmentos e máximo de borda mantido em 1 pixel.
- `arcs-96-phase0`: o desenho inteiro melhorou, mas a área perdida no círculo
  pequeno subiu de 6,31 para 10,31 px². Seu tamanho não deve ser sacrificado
  apenas porque a média do anel maior ficou melhor.
- `seam-384-phase0`: área divergente subiu de 256,94 para 285,06 px²; na
  faixa interna da emenda, 143,88 → 171,06 px². Segmentos: 28 → 27.
- `tips-96-phase0`: o máximo de erro de borda continuou em 2,85 pixels; reduzir
  segmentos de 54 para 36 não corrigiu a imprecisão das pontas rasterizadas.

União 60 é um contraexemplo mais claro à redução indiscriminada de complexidade:
em `seam-96-phase0`, 20 → 19 segmentos, mas área divergente 52,69 → 65,56 px².
A franja coral se estende pelo topo da região azul. A distância máxima por cor
passou de 1,25 para 15,50 pixels, enquanto a silhueta permaneceu exata. Isso
mede extensão de cor indevida, **não** um deslocamento global de 15 pixels.
Essa mudança foi rejeitada como padrão geral. Quina 60 também não demonstrou
vantagem agregada; a decisão anterior de 45 foi preservada.

A conferência `20260908-scale8` repetiu as quatro cenas de 96 pixels/fase zero
com medição a 8× (24 saídas). Confirmou as direções dos problemas locais:
perda do círculo 6,22 → 9,95 px² com comprimento 10; área divergente da emenda
52,75 → 66,00 px² com união 60. O máximo por cor desta última foi 19,38 pixels,
mostrando a sensibilidade de franjas muito finas à grade de medição.

Não houve fresta branca detectada na região interna da emenda em nenhuma das
144 saídas da rodada principal. Isso vale para esta fixture stacked, não é
prova de ausência de frestas em qualquer imagem ou renderizador.

### Instabilidade já existente e próximo alvo

Deslocar a cena `seam` apenas meio pixel já produz uma franja coral nas bordas
externas azuis com os ajustes **atuais**. Em 192 pixels, a área divergente é
137,13 px² na fase zero e 517,81 px² na fase 0,5. A inspeção das renderizações
confirmou a franja. Sua origem ainda não foi isolada entre pré-processamento,
tracing e simplificação de cor. Não atribuir causalidade a uma etapa sem teste.

Os círculos também mudam de complexidade com a fase (39 → 51 segmentos em
192 pixels), mesmo sem mudança da forma ideal. Portanto, resolução ou contagem
de cores sozinhas não justificam uma regra adaptativa de geometria.

### Decisão e regressões

Manter TODOS os parâmetros de produção e o backend. Comprimentos 6–10 continuam
como candidatos de pesquisa, não como regra pronta nem abordagem inteiramente
descartada. Rejeitar união 60 como padrão geral. A entrega desta etapa é a
avaliação controlada com um contraexemplo reproduzível, não uma promessa de
melhoria visual aplicada a todas as imagens.

Após o trabalho, o comparador foi repetido em
`outputs/geometry-regression-20260908/`: **36/36 SVGs idênticos byte por byte**
à baseline, abrangendo Perflex, cubo, Mickey, vaca, robô e detalhes únicos e
repetidos. A suíte passou de 25 para **37 testes**, todos aprovados, incluindo
calibração de distância, lacunas, detalhe ausente, antialias e equivalência do
controle. Não foram alterados `src/`, `main.py`, dependências Python nem as
fixtures antigas. Não houve commit automático, push ou exclusão de arquivos.

## 08/09/2026 — origem da franja subpixel e correções rejeitadas

Retomada a partir do commit limpo `d43d9d0`, com os 37 testes aprovados.
Objetivo: localizar a primeira etapa que introduz coral na borda azul da
fixture `seam`, antes de corrigir cores ou geometria indiscriminadamente.

### Causa localizada por etapas

Foi criado `tools/fringe_experiment.py`: três resoluções, fases 0/0,5 e
faixas externas longe da emenda. Resultado nas seis entradas:

- raster preparado idêntico à entrada;
- traçado direto idêntico ao traçado da imagem preparada;
- SVG preparado idêntico ao SVG final;
- coral externo ausente nos rasters e presente já no traçado, na fase 0,5.

Logo, neste caso, nem o pré-processamento nem a simplificação de cores causam
a franja. Ela nasce no backend. O SVG empilha coral no fundo, branco com um
recorte e a região azul por cima. Na fase 0,5, o azul começa mais para dentro
do que a abertura branca, expondo coral numa borda que era azul/branco.

Área de coral indevido nas três faixas externas, em pixels² da entrada:

| Resolução / fase | Entrada | Preparada | Traçado | Final |
| --- | ---: | ---: | ---: | ---: |
| 96 / 0 | 0 | 0 | 0 | 0 |
| 96 / 0,5 | 0 | 0 | 96,00 | 96,00 |
| 192 / 0 | 0 | 0 | 0 | 0 |
| 192 / 0,5 | 0 | 0 | 183,25 | 183,25 |
| 384 / 0 | 0 | 0 | 0 | 0 |
| 384 / 0,5 | 0 | 0 | 363,38 | 363,38 |

O experimento associa o defeito à filtragem do backend: `filter_speckle` 1,
2 e 4 mantêm a franja, enquanto 0 remove o coral indevido. Isso ainda não
identifica a função interna de Rust responsável, nem prova que a filtragem
explique todos os defeitos geométricos do projeto.

### Alternativas controladas

1. **`layer_difference` 0/4/8:** não removeu a franja.
2. **Precisão de cor 8:** não removeu a franja.
3. **Hierarquia cutout:** não resolveu e introduziu outros desvios; rejeitada
   como troca geral nesta versão.
4. **`filter_speckle=0`:** removeu coral indevido, mas preservou franjas de
   tons intermediários e resíduos. Em 192/fase 0,5, o resultado final passou
   de 3 caminhos/3 cores/1.837 bytes para 154 caminhos/13 cores/11.725 bytes.
   A inspeção mostrou faixa cinza e pequenas manchas na emenda. Não adotar.
5. **Normalização localizada de misturas externas:** troca pixels opacos
   matematicamente intermediários por fundo/cor vizinha de maior cobertura.
   Restrita a fundo exatamente uniforme e cores chapadas próximas; não usa
   cores específicas da fixture. Removeu o coral, mas deformou o contorno.

O quinto candidato foi aplicado às 24 entradas do ensaio, mantendo o mesmo
tracing e comparando sempre com o controle de produção:

| Caso | Área divergente atual → candidato (px²) | Máximo da silhueta atual → candidato (px) |
| --- | ---: | ---: |
| seam 96 / 0,5 | 259,25 → 204,94 | 0,71 → 1,25 |
| seam 192 / 0,5 | 517,81 → 429,69 | 0,71 → 1,25 |
| seam 384 / 0,5 | 1.073,56 → 935,38 | 0,71 → 1,50 |
| diagonals 96 / 0 | 131,44 → 149,75 | 0,75 → 1,25 |
| arcs 192 / 0,5 | 267,19 → 305,19 | 0,90 → 0,90 |

A média de área divergente melhorou de 0,9865% para 0,9393%, mas os segmentos
subiram de 1.186 para 1.287 e houve regressões locais. **Rejeitado como regra
de produção.** O código fica isolado em ferramentas para reprodução da hipótese,
não conectado ao motor. Não reduzir a exigência de contorno para aprová-lo.

Não houve fresta branca na faixa interna da emenda com esse candidato. Medir
apenas coral indevido ou apenas frestas teria aprovado uma solução que deforma
a silhueta; os critérios separados cumpriram seu propósito.

### Reprodutibilidade e proteção

- `outputs/geometry/fringe-final/report.json`: diagnóstico final a 4×.
- `outputs/geometry/fringe-final8/report.json`: conferência a 8×. Nela, a franja
  atual nas fases 0,5 foi 96,00 / 183,66 / 364,55 px²; as conclusões se mantêm.
- `outputs/geometry/exterior-snap-sweep/report.json`: candidato nas 24 entradas.
- `outputs/geometry/fringe-regression-sweep/`: ensaio original repetido; mesmos
  resultados das seis configurações, sem alteração dos SVGs de controle.
- `outputs/geometry-fringe-regression/`: os 36 SVGs antigos permaneceram
  idênticos byte por byte. `src/`, `main.py` e dependências não foram alterados.

Foram acrescentados testes da medição de área/extensão da franja, invariância
de escala, separação de cor legítima/fresta e limites do candidato: **43 testes
aprovados** na suíte completa. A hipótese
de borda não foi promovida a correção: a causa foi localizada e as alternativas
simples foram descartadas com evidência. O próximo passo deve investigar a
filtragem interna do backend fixado, não retunar cores ou aumentar suavização.

## 2026-09-08 — Segmentação interna: causa confirmada, patches rejeitados

### Decisão: categoria B, sem mudança de produção

A causa foi localizada e observada em execução. Duas mudanças pequenas na escolha
do vizinho não atenderam aos critérios de segurança. A versão nova tem um modo que
melhora este defeito específico, mas também falhou nas regressões. **Não manter os
patches como correção, não migrar e não compensar o problema com cores.**

Isso não prova que todo patch pequeno possível falharia. Prova que as duas regras
locais ensaiadas são insuficientes; uma solução segura ainda precisa tratar a
atribuição espacial da faixa, em vez de simplesmente escolher outro destino para
a região inteira. Não iniciar uma fork grande com base só neste experimento.

### Estado, fontes e controle

- Partida limpa no commit `6bc8579`; 43 testes aprovados antes da investigação.
- Baseline novamente produzida em `outputs/geometry/backend-source-baseline/`.
  Mesmo `seam`, tamanhos 96/192/384, fases 0/0,5, render 4×, filtro 4, spline,
  stacked, precisão de cor 5, quina 45, layer 16, comprimento 4, splice 45,
  10 iterações e precisão de coordenadas `None`.
- Fonte exato: sdist do [pacote Python 0.6.15](https://pypi.org/project/vtracer/0.6.15/),
  cujo `cmdapp` é o núcleo Rust **0.6.12**, com **visioncortex 0.8.10** no Cargo.lock.
  Não confundir o número do pacote Python com o comentário do SVG.
- URLs e SHA256 de cada arquivo em `tools/backend_probe/sources.json`. O Cargo.lock
  da sonda fixa todas as suas dependências transitivas nas versões/checksums do
  lock original. Nenhuma consulta a `master` foi usada como fonte equivalente.
- Sonda Rust 1.90.0 compilada para WASI, executada por Node 24.19.0. Sharp 0.35.4 /
  librsvg 2.62.91; Python 3.12.14, Pillow 12.3.0, NumPy 2.5.2, OpenCV 5.0.0.93.
  Cada ensaio registra suas versões. Toolchain e fontes ficam isolados em outputs.
- Com o patch experimental desligado, o SVG da sonda é **byte a byte idêntico ao
  retorno UTF-8 da API nativa nos 24 casos geométricos**, antes da conversão LF/CRLF
  na gravação pelo Windows. Não foi usado um tracer aproximado como controle.

### Caminho concreto dos pixels ao SVG

As referências abaixo são relativas às fontes verificadas, não aos arquivos Python
do ChromaPath. A sonda também salva a imagem segmentada, antes de gerar curvas.

1. `cmdapp/src/python.rs::convert_pixels_to_svg` cria `ColorImage` e passa por
   `construct_config` → `converter.rs::convert` → `Config::into_converter_config`.
   **O filtro é elevado ao quadrado: 4 significa área 16**, não quatro pixels.
2. `converter.rs::color_image_to_svg` aplica keying de transparência quando cabível
   e chama `color_clusters::Runner`. No caso seam, todos os pixels são opacos.
3. `runner.rs::Runner::builder` configura as funções `same`, `diff`, `deepen` e
   `hollow`. `BuilderImpl::stage_1` agrupa pixels com a comparação RGB quantizada.
   `prepare_stage_2` inicializa médias/resíduos e ordena regiões por área.
4. `builder.rs::BuilderImpl::stage_2` obtém adjacências de quatro vizinhos via
   `Cluster::neighbours_internal`, calcula `runner.rs::color_diff` (**distância
   RGB L1, não Delta E**) e ordena os candidatos por diferença/ID. O primeiro é
   escolhido como destino. A decisão não considera a extensão da fronteira comum.
5. A função `runner.rs::patch_good` decide se uma região pode sobreviver como
   camada. Exige `good_min_area < area < good_max_area`. Com filtro positivo,
   exige também `perimeter < area`. O perímetro é o número de pixels de borda da
   máscara binária, não comprimento vetorial. **Uma faixa de um pixel de espessura
   tem perímetro igual à área e é rejeitada mesmo tendo centenas de pixels.**
   Ainda é necessário que a diferença ao vizinho ultrapasse `deepen_diff`.
6. Quando `deepen=false`, `merge_cluster_into` transfere `residue_sum` ao destino
   e chama `combine_clusters`: reatribui todos os `cluster_indices`, transfere
   todos os índices dos pixels e agrega soma de cores/retângulo. A origem fica
   vazia. Seus pixels não viram transparência: **o vizinho escolhido os herda**.
   Isso muda área, média e adjacências das próximas decisões.
7. Quando `deepen=true`, a região é registrada em `clusters_output` e preservada
   como camada, mesmo sendo agregada ao ancestral por `combine_clusters_clone`.
   `hollow` registra os índices dos furos quando existe só um vizinho.
8. `color_image_to_svg` percorre `clusters_output` em ordem inversa.
   `Cluster::to_compound_path` cria a máscara com `to_image_with_hole(..., false)`,
   extrai componentes/contornos e ajusta as curvas. `SvgFile` usa `residue_color`
   como preenchimento. O empilhamento mostra o coral onde a faixa já foi absorvida;
   ele não inventa essa atribuição durante a serialização.

### Evidência observada: a região longa é realmente fundida

Em `seam-192-phase0.5`, acompanhamos o pixel `(20,40)`, índice 7700. Logs completos:
`outputs/backend-investigation/geometry-v1/seam-192-phase0.5/control.jsonl`.

| Origem | Área / perímetro | Cor média | Destino | Decisão |
| --- | ---: | --- | --- | --- |
| 555 | 1 / 1 | `#899EB4` | 499, mesma cor | merge sem camada |
| 196 | 75 / 75 | `#899DB3` | 499, então com 229 pixels | merge sem camada |
| 499 | 304 / 304 | `#899EB4` | 502, com 304 pixels, `#BC827E` | merge sem camada |
| 502 | 608 / 608 | `#A29099` | 426, com 11.406 pixels, `#EE6448` | merge sem camada |
| 348, azul | 11.395 / 451 | `#143D68` | ancestral 426 | preservado como camada |

No merge 499→502, as diferenças ordenadas são 133 para 502, 267 para o coral
426 e 290 para branco/azul. Depois da fusão das faixas, 502→426 tem diferenças
201 para coral, 274 para azul e 306 para branco. A média e a nova adjacência
propagam a atribuição incorreta. A camada coral final tem resíduo `#EA674C`.

Hipótese confirmada: **quando faixas finas antialiased de fronteiras diferentes
se tornam uma região comum, a rejeição de regiões finas impede que sobrevivam
como camadas; a seleção global por cor transfere a faixa inteira a um vizinho,
cuja área passa a alcançar bordas que deveriam pertencer ao azul/branco.**

Na imagem segmentada, antes do ajuste de curvas, já existem 192 px² de coral
indevido nas ROIs externas; após o tracing, a medida é 183,25 px². Entrada e
pré-processamento continuam iguais. Não é só suavização ou pós-processamento.

### Dois patches mínimos, uma variável por experimento

O patch pequeno fica em `tools/backend_probe/visioncortex-0.8.10-experiment.patch`,
aplicado somente à fonte ignorada em outputs. As duas opções são mutuamente
exclusivas e não mudam `patch_good`, filtro, Delta E ou parâmetros das curvas.

- `solid-neighbour`: para uma faixa fina cujo vizinho mais próximo também é fino,
  prefere o sólido mais próximo quando há ao menos dois sólidos. Mantém merges
  de cor idêntica. **Insuficiente:** o coral ainda pode ser o sólido de menor
  distância global; a maior parte da franja permanece.
- `boundary-contact`: para faixa fina e distância não nula, prefere o vizinho com
  maior contato de quatro vizinhos. **Rejeitado:** reduz a franja, mas não a zera
  e muda a propriedade de pontas/diagonais. Também altera o resíduo branco.

Área de coral indevido, em px² da entrada, medida nas mesmas ROIs a 4×:

| Tamanho, fase 0,5 | Controle | Sólido | Contato | Alpha tradicional | Alpha watershed |
| --- | ---: | ---: | ---: | ---: | ---: |
| 96 | 96,000 | 81,000 | 4,438 | 96,000 | 0 |
| 192 | 183,250 | 162,000 | 8,875 | 183,250 | 0 |
| 384 | 363,375 | 326,375 | 17,750 | 363,375 | 0 |

Nas três fases zero, todas as opções têm zero de coral externo. Isso, sozinho,
não significa geometria correta. Em `tips-96-phase0.5`, o patch por contato
piora o máximo da silhueta de **2,828 para 6 px**. Há aumento desse máximo em
13/24 casos. Em 192/fase0,5, controle e dois patches continuam com **3 paths e
3 cores**, apesar das geometrias diferentes: contagens não detectariam o defeito.

### Versão nova: melhora específica, não uma migração aprovada

Foi testada a wheel oficial Windows x64 **1.0.0a3**, com núcleo Rust
**1.0.0-alpha.3** e visioncortex **0.9.1**, em outro processo Python. Fontes,
wheel e SHA256 estão no mesmo manifesto; requirements e ambiente do produto
permaneceram intactos.

O [release 1.0.0-alpha.3](https://github.com/visioncortex/vtracer/releases/tag/1.0.0-alpha.3)
registra uma correção de filamentos no watershed. Ela não é uma correção do
`color-cluster` tradicional. Inspecionamos o fonte distribuído: no modo clássico,
`frontend/color_cluster.rs::ColorClusterFrontend::prepare` configura o mesmo
Runner, `patch_good` mantém a rejeição por perímetro e `stage_2` continua escolhendo
o vizinho por diferença RGB antes de agregar toda a região. Isso explica por que
a franja medida ficou exatamente igual nas seis fixtures.

O novo `frontend/watershed.rs` implementa outra segmentação:
`WatershedHierarchy::build` constrói a hierarquia do grafo de pixels;
`cut` corta por persistência, chama `snap_boundaries`, reconstrói adjacências e
usa `absorb_small`. `snap_boundaries` reatribui **pixels de fronteira** com base
nos flancos locais e chama `absorb_fragments` para fragmentos desconectados.
Não equivale a trocar duas linhas no clusterizador antigo.

Os dois modos foram executados com quinas 45, filtro 4, spline/stacked e sem nova
otimização ou simplificação de curvas. No watershed, `detail=128` é o padrão do
novo frontend, sem equivalência direta com `color_precision=5`. Não retunamos
nenhum desses valores. O pós-processamento ChromaPath é o mesmo; nas seis seams,
as medidas de franja **bruta e final são iguais**, portanto o coral não foi
escondido pela simplificação de cores.

Resultados e limites:

- Watershed zera o coral indevido nas seis seams e não cria fresta branca na ROI
  interna da emenda. Entretanto, mantém faixas intermediárias visíveis na borda;
  zero coral não significa eliminação de todos os resíduos geométricos/cromáticos.
- Em 192/fase0,5, passa de 3 paths/3 fills/1.837 bytes para **17/7/5.580**. Alguns
  fills pertencem a ancestrais sobrepostos: contagem de fills não é contagem de
  tons visíveis. A inspeção visual também confirmou faixas intermediárias.
- Nas 24 geometrias, a área de divergência aumenta em **11 casos**. O máximo da
  silhueta aumenta em 2: arcs-384/fase0,5 (0,901→1,031 px) e diagonals-96/fase0
  (0,750→1,118 px). Não reduzir os critérios para aprovar essa troca.
- Repetidos os 12 casos anteriores. Modo clássico alpha: mesmas contagens e
  nenhuma diferença RGB maior que 8; 8 renders exatamente iguais e 4 com
  diferenças muito pequenas de rasterização/serialização. Não afirmar identidade
  byte a byte entre versões diferentes.
- Watershed: cubo 29→36 paths, Perflex 11→36, Mickey 31→33, vaca 43→36. Mais
  importante, no cubo o RGBA `(0,0,0,0)` do fundo preparado vira **preto opaco**,
  enquanto o controle renderizado sobre branco é branco. A implementação
  watershed não aplica o keying de transparência do frontend clássico.
- Losangos repetidos e estrela única seguem presentes; os respectivos pares
  limpo/ruidoso produzem SVGs idênticos entre si no watershed, mas com mudança de
  cores/contornos em relação ao controle. No robô, o novo modo produz 36 paths/12
  fills no limpo e 22/6 no ruidoso, contra 17/5 nos dois controles. Igualdade de
  contagens no controle não implica que esses dois SVGs antigos sejam idênticos.
- As diferenças de imagens reais medem mudança, não fidelidade: não temos
  referência vetorial exata para elas. A perda de transparência, por outro lado,
  é uma regressão objetiva e suficiente para bloquear migração automática.

### Teste e reprodutibilidade

`tools/check_backend_fringe.py` verifica ocupação de coral nas ROIs e rejeita
resultados sem uma das regiões principais. Executado contra as rasterizações
de 192/fase0,5: **controle falha (exit 1, 183,25 px²); watershed passa (exit 0)**.
É um critério específico da franja, não aprovação global do backend novo.

Quatro testes adicionais em `tests/test_backend_fringe.py` verificam a aprovação
do caso limpo, detecção de faixa longa sem mudar a paleta, rejeição de regiões
apagadas e detecção de um único pixel na grade 4×. **47 testes passaram** na suíte
completa. Nenhuma falha conhecida foi disfarçada de correção de produção.

Artefatos desta sessão (outputs ignorados; scripts e patch versionáveis):

- `outputs/backend-investigation/geometry-v1/report.json`: 24 casos, controle
  original, candidatos, logs e máscaras antes das curvas.
- `outputs/backend-investigation/alpha3-final/report.json`: mesmos 24 casos na
  alpha, dois frontends, incluindo comparação da franja bruta/final.
- `outputs/backend-investigation/regressions-control/report.json`: 12 casos e
  **36 SVGs de produção novamente idênticos byte a byte à baseline anterior**.
- `outputs/backend-investigation/regressions-alpha3/report.json`: comparação
  de renders, contagens e limpeza/detalhes nas duas opções da alpha.
- [Instruções completas da sonda](../tools/backend_probe/README.md): fontes
  verificadas, compilação isolada, logs, ensaios e comandos do teste vermelho/verde.

`src/`, `main.py`, `requirements.txt` e os parâmetros do produto não foram
alterados. Não houve commit nem push automático. Próxima investigação: formular
uma atribuição **local** da faixa fina, com teste de topologia e cobertura, antes
de permitir sua absorção global; não repetir os dois seletores já rejeitados.

## 2026-09-08 — Divisão espacial antes do merge: viável parcialmente, não aprovada

### Escopo e hipótese

Retomada a partir de `5406242`, com árvore limpa e 47 testes aprovados. Nesta
rodada não foram revisitados outros backends, Delta E, simplificação de cores
nem os dois seletores globais já rejeitados. O pré/pós-processamento e todos os
parâmetros de produção permaneceram iguais.

Hipótese: **se uma faixa rejeitada tocar vizinhos diferentes em trechos diferentes,
uma propagação restrita à própria faixa pode repartir seus pixels entre destinos
locais, impedindo que o coral herde uma borda distante.** Não basta trocar o único
destino do merge: é preciso transferir subconjuntos diferentes de pixels.

Implementação experimental adicional:
`tools/backend_probe/visioncortex-0.8.10-local-split.patch`, aplicado depois do patch
de instrumentação anterior. O pacote Python instalado continua intacto. A fonte
foi reconstruída offline e comparada com a usada na compilação.

### Operação implementada e limites de segurança

Em `BuilderImpl::stage_2`, **depois da decisão original de rejeição** (`!deepen`)
e antes de `merge_cluster_into`, a sonda chama `local_partition`. Ela só considera:

- região fina com pelo menos dois pixels, perímetro igual à área e diferença não
  nula ao vizinho original; filtro zero não ativa o experimento;
- região folha, sem camadas filhas/furos registrados, com todos os seus pixels
  ainda ativos e soma residual igual à soma total;
- pelo menos dois vizinhos sólidos, com área não inferior à origem. Essa restrição
  mantém a fila crescente de áreas válida, mas limita a generalidade da proposta.

Pixels da faixa que tocam um destino por quatro vizinhos são sementes. Uma fila
de prioridade propaga cada destino **somente por pixels da origem**. Agrupam-se
os pixels pelo destino vencedor; cada grupo pode conter trechos separados, mas
cada trecho precisa se ligar ao destino por um caminho de quatro vizinhos.
Se faltar uma semente acessível para qualquer pixel, volta-se ao merge original,
sem aplicar uma partição parcial.

Uma segunda busca verifica a ligação de cada pixel ao destino. A transferência
confere a contagem total, atualiza índices, somas/resíduos, retângulos e fila de
áreas dos destinos, depois esvazia a origem. Não cria camadas extras, não deixa
pixels sem dono e não altera `patch_good` ou os limites de speckles.

**Limite importante:** ligação de cada trecho ao destino não prova conectividade
do desenho final. Uma ponte legítima pode ser entregue ao fundo e deixar de unir
dois lobos de uma forma. Isso foi observado, não apenas levantado como risco.

### Critérios comparados

| Variante | Critério local | Aplicação |
| --- | --- | --- |
| Controle | região inteira para o vizinho escolhido pelo backend | original |
| `geodesic` | menor distância dentro da faixa a uma semente adjacente | toda folha elegível |
| `contact` | mesma distância; desempate por contato da semente em janela 3×3 | toda folha elegível |
| `long` | geodésico | apenas área maior que `filter_speckle²` |

Depois dos critérios geométricos, os empates usam a diferença RGB/ID já utilizada
pelo backend. Não há nova tolerância de cor, pintura de borda, exceção por nome
ou mudança de parâmetros de traçado. O corte de `long` é o próprio limite de
speckles existente (16 na fixture), não um limiar ajustado à imagem.

No caso 192/fase0,5, `long` fez cinco operações. Exemplos dos logs:

- região 273, 76 pixels → branco 2: 1, azul 348: 1, coral 426: 74;
- região 499, 229 pixels → branco 2: 228, coral 426: 1.

A cadeia antiga 499→502→426 deixa de transferir toda a faixa externa ao coral.
Os IDs/tamanhos mudam durante o ensaio porque as primeiras repartições já mudam
as fusões seguintes; não comparar IDs como se o estado ainda fosse o controle.

### Franja: resultado antes e depois das curvas

Nas seis seams, os três candidatos zeraram o coral indevido **no mapa segmentado**.
Todos os 42 casos controlados (24 antigos + 18 novos) mantiveram cobertura raster
completa. Entretanto, o SVG spline não passou no teste final da franja:

| Tamanho, fase 0,5 | Controle SVG | Geodésico SVG | Contato SVG | Conservador SVG |
| --- | ---: | ---: | ---: | ---: |
| 96 | 96,0000 | 0 | 0 | 5,0625 |
| 192 | 183,2500 | 10,0625 | 10,3750 | 10,0625 |
| 384 | 363,3750 | 20,1250 | 20,6250 | 20,1250 |

Unidade: px² da entrada, nas mesmas ROIs externas, render a 4×. Nas fases zero,
a franja medida é zero em todas as opções. A opção conservadora reduz cerca de
95% do coral externo nas fases fracionárias, mas não atende ao critério de zero.

Para separar partição de ajuste de curvas, foi feita uma **ablação diagnóstica**:
`tools/local_split_contours.py` gera contorno pixel e spline da mesma partição
`local-long`. As seis máscaras RGBA são idênticas entre os dois modos. Contornos
pixel dão zero nas seis ROIs; splines dão 5,0625 / 10,0625 / 20,125 nas fases 0,5.
Isso localiza o coral residual desta tentativa na conversão da máscara em curvas
e no empilhamento resultante. Não foi adotado modo pixel como correção, nem
retunada a suavização. Há pequenos componentes visuais adicionais após as curvas.

O controle cria um falso anel coral ao redor do azul: sua máscara tem um furo
que a referência não tem. Remover esse falso furo é melhoria, não regressão de
topologia. O gate usa a referência conhecida para fazer essa distinção.

### Pontas, diagonais, curvas e contraexemplos

O ensaio inclui os 24 casos geométricos anteriores e três novas cenas próprias
em 96/192/384, fases 0/0,5: linhas finas de larguras diferentes, dois lobos unidos
por um pescoço fino e uma junção de três regiões. Fontes vetoriais reproduzíveis
em `tools/local_split_fixtures.py`; nenhuma imagem privada é necessária para elas.

- **Melhor equilíbrio: `long`.** Seus 12 SVGs de pontas/diagonais são exatamente
  iguais ao controle. Nos 24 casos antigos, só arcs-192/fase0 aumenta o máximo
  da silhueta, de 1,000 para 1,031 px. Há outras diferenças de área em curvas.
- Geodésico amplo piora o máximo da silhueta em 14/24 casos; contato, em 16/24.
  Em tips-192/fase0,5, os máximos são 2,5 px no controle, 4,257 no geodésico,
  5,006 no contato e 2,5 no conservador. Contato 3×3 não se mostrou superior.
- **Regressão decisiva em thin-neck-96/fase0:** todos os candidatos retiram a
  ponte azul. O controle e a referência têm uma região conectada; os candidatos
  têm duas. Na ROI da ponte, área descoberta passa de 0 para **21 px²**. No
  conservador, o máximo da silhueta passa de 0,901 para **11,045 px**.
- Em thin-lines-384/fase0,5, o conservador perde cobertura das linhas de 2 e 4
  unidades da referência: 291 e 295 px² descobertos, respectivamente, contra
  zero no controle dessas ROIs. O máximo da silhueta passa de 0,707 para 1,5 px.
- Algumas linhas ainda menores já eram apagadas pelo controle; isso é uma
  limitação anterior, não um sucesso do candidato nem uma nova regressão.
- As junções melhoram em área total de diferença em vários casos, mas têm
  regressões locais de cobertura/componentes. Uma média global menor não aprova
  a solução se uma ponte, um detalhe ou uma junção piorar.

O gate geométrico reprovou geodésico em 28/42 casos, contato em 31/42 e conservador
em 11/42. Os motivos incluem franja residual, silhueta, topologia e cobertura
local; não são simplesmente contagens de paths/cores.

### Imagens anteriores e controle de produção

Repetidos os 12 inputs antigos com os três candidatos, além do controle da sonda.
Os **36 SVGs de produção foram regenerados e continuam byte a byte iguais à
baseline**. A sonda desligada também equivale à API nativa nos 24+18+12 inputs.

No conservador:

- Mickey, mascotes ruidosos, losangos repetidos e estrela única têm renders
  exatamente iguais aos respectivos controles;
- os pares limpo/ruidoso de losangos e estrela preservam seus detalhes; não
  reapareceram resíduos visíveis nesses casos;
- cubo mantém 29 paths/5 fills, mas 4.454 pixels do render mudam mais que 8 em
  algum canal; Perflex passa de 11 para 10 paths e muda 139 pixels nesse critério;
- os mascotes limpos mudam 4.520 pixels nesse critério, apesar de manter 17/5;
- **vaca passa de 43 para 48 paths, mantendo 8 fills; seus contornos finos claros
  ficam fragmentados**, confirmado por inspeção visual. São 9.394 pixels com
  diferença maior que 8. É uma regressão de detalhe, não somente de tamanho;
- não mudou a máscara de pixels cobertos/transparentes da sonda nos 36 resultados
  experimentais. O canal alpha médio de alguns clusters do cubo muda (719 pixels
  no conservador), mas não cruza zero; a serialização SVG usa fill RGB e não esse
  alpha médio. Não confundir igualdade de cobertura com igualdade de todos os
  valores do canal alpha.

Não há ground truth vetorial para os samples locais: diferenças RGB medem mudança,
não fidelidade. A ponte perdida, as linhas descobertas e o contorno fragmentado
são evidências específicas de regressão, além dessas contagens.

### Testes, reprodução e decisão

**55 testes aprovados, incluindo três integrações com Rust/Node.** Sem as
variáveis opcionais, esses três testes são marcados como ignorados. Os novos
testes verificam cobertura, ligação ao destino, topologia, detecção da ponte
perdida, controle nativo exato e inatividade da partição com speckle zero.

`tools.local_split_acceptance` é o gate separado de aprovação dos candidatos:
**continua vermelho (exit 1)**. Suíte de ferramentas verde não significa patch
aprovado. Em especial, o teste de segmentação passa enquanto a aceitação do SVG
e dos detalhes falha. Nenhum resultado parcial foi promovido ao produto.

Artefatos em `outputs/backend-investigation/`:

- `local-geometry-final/report.json`: 24 controles/candidatos, logs, máscaras,
  topologia, ROIs e renders 4×;
- `local-counterexamples-final/report.json`: 18 contraexemplos, mesma comparação;
- `local-regressions-final/report.json`: 12 casos reais/anteriores e 36 SVGs de
  produção verificados; rasterizações para inspeção lado a lado;
- `local-contours-final/report.json`: máscaras iguais, contorno pixel versus
  spline, comprovando a origem do resíduo posterior;
- `local-source-check/`: aplicação offline dos dois patches, fonte reproduzido;
- instruções em `tools/backend_probe/README.md`, opção `--local`, sem dependências
  novas de produção. O binário dos ensaios foi preservado em `target-local`; a
  ablação usa `target-local-diagnostic`.

**Conclusão:** a divisão local é viável como operação de partição e remove a
atribuição distante na máscara da fixture, mas **os critérios testados não são
seguros para o desenho**. Geodésico restrito a regiões maiores que o limite de
speckles é o melhor ponto de partida, não uma correção aprovada.

Próximo incremento: antes de qualquer integração, testar um veto/proteção de
pontes e continuidade de traços finos na própria partição, usando thin-neck e
os contornos da vaca como reprovações obrigatórias. Depois disso, se a partição
passar, investigar restrições de contorno compartilhado para impedir que curvas
independentes exponham a camada inferior. Não esconder resíduos com cores, não
adotar modo pixel e não iniciar uma reescrita ampla sem um novo experimento limitado.
Não houve commit, push ou alteração de `src/`, `main.py` ou `requirements.txt`.

## 2026-09-09 — Proteção de pontes e barreiras: progresso parcial, sem promoção

### Escopo e hipótese

Continuação da divisão local, partindo de `local-long`. Nenhuma alteração no
produto, Delta E, simplificador, watershed ou ajuste de curvas. O problema
investigado foi a perda da ligação que uma faixa rejeitada representa, embora
cada trecho reassociado continue ligado ao seu destino.

Foi acrescentado um patch de pesquisa de aproximadamente 50 linhas ao builder:
`tools/backend_probe/visioncortex-0.8.10-stroke-guard.patch`, aplicado depois dos
patches de instrumentação e divisão espacial. A proteção testa uma distribuição
ainda não aplicada e pode **vetar toda a divisão**, retomando o merge original.
Não preserva faixas como novas camadas nem desliga a limpeza de pequenos resíduos.
É uma hipótese geométrica para proteger conexões/barreiras, não uma prova geral
de preservação topológica.

Quatro critérios foram comparados, com os mesmos parâmetros de `local-long`:

| Modo | Condição de veto |
| --- | --- |
| `adjacent` | Mesmo ID sólido nos lados opostos, horizontal/vertical, alcance 1 |
| `span` | Mesmo ID sólido nos lados opostos, horizontal/vertical, alcance 2 |
| `diagonal` | Igual a span, incluindo as duas diagonais |
| `barrier` | Igual a span, aceitando também IDs distintos com média RGBA exatamente igual |

A busca atravessa somente pixels da origem; para na primeira região diferente,
na borda da imagem ou no alcance. Os lados devem ser destinos sólidos elegíveis.
Um único encontro cancela a partição inteira. `barrier` não usa aproximação
cromática nem novo limiar: compara `Cluster::color()` por igualdade. Isso
reconhece o interior e o exterior separados por um contorno da mesma forma que
qualquer outro par de regiões com cor idêntica; não é regra específica para branco.

### Amostra e controles

- 24 geometrias anteriores, incluindo seis seams;
- 18 contraexemplos anteriores;
- 12 casos novos: ponte inclinada 30° e elipse/curva aberta de traço 1,5;
  tamanhos 96/192/384, fases 0/0,5, referências SVG livres no repositório;
- 12 entradas anteriores reais/sintéticas, com nova geração dos 36 SVGs de produção;
- mesmas versões e renderização Sharp/librsvg 4× da rodada anterior;
- controle nativo exigido byte a byte em todos os 54 casos controlados e nas
  12 entradas anteriores; os 36 SVGs de produção permaneceram iguais à baseline.

Relatórios finais em `outputs/backend-investigation/`:

- `guard-barrier-geometry/report.json`;
- `guard-barrier-counterexamples/report.json`;
- `guard-barrier-stress/report.json`;
- `guard-barrier-regressions/report.json`.

As pastas `guard-geometry`, `guard-counterexamples`, `guard-stress` e
`guard-regressions` preservam a primeira rodada, sem `barrier`.
O binário final está em `target-guard-barrier/wasm32-wasip1/release/`;
SHA256 `ea6d0afaa5d6ae9ab01d89815b8e9806eafdf55b722f6a34eccec8a610e810c2`.
O fonte foi reconstruído offline em `guard-barrier-source-check` e comparado
com a árvore compilada, igual após normalizar quebras de linha.

### Pontes: alcance 1 foi insuficiente; alcance 2 protege o caso original

Em `thin-neck-96-phase0`, a divisão sem proteção e `adjacent` deixam duas
regiões azuis e apagam 21 px² da ponte na ROI. `span` e `barrier` preservam uma
região conectada, cobertura perdida zero e SVG bruto idêntico ao controle.
O erro máximo da silhueta volta de 11,0454 para 0,9014 px.
O log registra o veto da origem 200, área 48, pixel 3301, direção vertical.

Esse sucesso não significa preservação de toda linha: `thin-lines-384-phase0.5`
continua pior nos modos axial/barrier; o veto diagonal protege esse caso.
Na ponte inclinada de 96px, parte da ligação já falta no controle. Não atribuir
essa limitação preexistente ao novo patch, nem apresentar ausência de nova
regressão como recuperação da referência original.

### Contorno fechado: identidade de cluster não equivale a identidade de cor

O novo `curved-stroke-192-phase0` expôs a limitação do teste de mesmo ID:
interior e exterior brancos são clusters diferentes, separados pela elipse.
`span` fragmenta a região azul (2→3 componentes contando também a curva aberta)
e eleva a área perdida da elipse de 49,25 para 458,375 px².

`barrier` identifica os lados de mesma cor, preservando **SVG bruto exatamente
igual ao controle** nas duas fases de 192px. A elipse e a curva aberta mantêm
os dois componentes e o furo legítimo. A área perdida volta a 49,25 / 68,25 px².
Os defeitos que já existem no controle permanecem: isso é proteção contra
regressão, não melhoria da curva original.

Nas imagens da vaca, a inspeção visual confirmou recuperação dos contornos das
orelhas com `barrier`; as laterais abertas do rosto continuam fragmentadas.
Logo, nem mesmo esse critério mais útil está aprovado.

### Franja: a proteção de barreira conserva o ganho da divisão

Área de coral indevido, em px² da imagem de entrada, fases 0,5:

| Tamanho | Controle SVG | `long` / `span` / `barrier` SVG | `diagonal` SVG | `barrier` segmentado |
| --- | ---: | ---: | ---: | ---: |
| 96 | 96 | 5,0625 | 80,75 | 0 |
| 192 | 183,25 | 10,0625 | 162 | 0 |
| 384 | 363,375 | 20,125 | 324 | 0 |

As três fases zero permanecem sem coral externo. `barrier` mantém zero na
segmentação das seis seams, com os mesmos resíduos pós-spline de `local-long`.
Não houve nova ablação de curvas: o bloqueio geométrico/topológico ainda impede
avançar para esse trabalho. O teste diagonal, apesar de menos reprovações por
contagem, foi rejeitado porque cancela splits em cantos e devolve a franja ao
mapa segmentado (80/162/324 px²). Não escolher candidato só pelo número de casos verdes.

### Regressões, cobertura e detalhes

O gate completo de 54 casos retorna exit 1 para todos os candidatos:

| Candidato | Casos reprovados |
| --- | ---: |
| `long` | 15 |
| `adjacent` | 13 |
| `span` | 12 |
| `diagonal` | 7 |
| `barrier` | 10 |

As dez reprovações de `barrier` são: `arcs-192-phase0`; as três seams na fase
0,5 (franja/topologia após curvas); `thin-lines-384-phase0.5`;
`thin-neck-192-phase0.5` (erro máximo 0,75→0,7906, não nova quebra da ponte);
as três `triple-junction` na fase 0,5; `curved-stroke-384-phase0`
(área perdida da elipse 368,125→371,9375 px²).

Não apareceu pixel descoberto no raster segmentado de nenhum dos 54 casos,
em nenhum modo. As máscaras de cobertura alpha zero/não zero das 12 entradas
anteriores também foram iguais ao controle para todos os cinco candidatos.
Isso não implica igualdade do valor alpha médio ou preservação dos detalhes.
Os 12 SVGs brutos de pontas e diagonais de `barrier` ficaram idênticos ao controle.

Nas imagens anteriores, `barrier` mantém renders idênticos de Mickey, robôs
ruidosos, losangos limpos/ruidosos e estrela limpa/ruidosa. Mudanças RGB >8:

| Imagem | `long` | `barrier` |
| --- | ---: | ---: |
| Cubo | 4454 | 4466 |
| Perflex | 139 | 91 |
| Vaca | 9394 | 5557 |
| Robô limpo (cada uma das duas entradas equivalentes) | 4520 | 4321 |

São contagens de **mudança**, não medidas de fidelidade a um SVG de referência
inexistente. Na vaca, o controle tem 43 paths/8 cores e `barrier`, 46/8; a
paleta igual não aprova o contorno. A inspeção visual, não só os números,
confirmou que as laterais continuam incompletas.

### Verificação e decisão

63 testes passaram, incluindo oito integrações WASI opcionais. Os novos testes
comprovam a ponte protegida, a barreira de IDs distintos, controle nativo exato,
desativação com filtro zero e a regressão conhecida do modo diagonal. O gate
também tem casos unitários para perda local sem mudança de componentes e para
remoção de um falso furo do controle. Suíte verde valida a pesquisa, não aprova
o backend experimental. Sem as variáveis WASI, oito testes são ignorados.

**Melhor ponto de partida: `local-guard-barrier`, ainda rejeitado.** A hipótese
de veto local é útil para pontes e barreiras fechadas, mas um encontro bilateral
de alcance fixo não resolve contornos abertos nem junções e pode abortar uma
faixa inteira por causa de um canto. Não ampliar alcance, adicionar tolerância
cromática ou integrar ao produto para esconder esses limites.

**Próximo incremento delimitado:** instrumentar as partições que ainda apagam
traços abertos (`thin-lines-384-phase0.5` e uma lateral da vaca), registrando
origem, vizinhos e atribuições antes/depois. Determinar se a continuidade está
distribuída por vários clusters intermediários, hipótese ainda não comprovada.
Usar o contorno fechado de 192px e a ponte como controles que já foram recuperados,
seam como controle positivo obrigatório e os 54 casos como regressão.
Formular uma proteção de ligação/barreira a partir desse contexto antes de
tentar proteção por trechos em vez do veto de toda a origem. Só depois de
preservar detalhes e cobertura abrir o experimento de contornos compartilhados.

Nenhuma alteração em produção, commit ou push nesta rodada.

## 2026-09-10 — Continuidade aberta: investigação de 09/09 concluída

### Causas observadas, não apenas hipótese

A instrumentação agora registra, para um pixel escolhido, as regiões vizinhas,
suas áreas/perímetros/cores médias, uma janela 13×13 de IDs antes/depois e as
atribuições da origem completa quando ela tem até 4096 pixels. Os estágios
`proposal` e `accepted` distinguem distribuição simulada de distribuição aplicada.
`whole` registra o mapa de IDs do merge original: quando `deepen=true`, há uma
camada preservada, portanto esse mapa sozinho não representa a imagem final.
O observador não altera decisões. Logs e cores abaixo são anteriores ao spline.

`tools/open_stroke_context.py` reproduz quatro observações: a linha perdida,
a lateral esquerda da vaca, o canto do retângulo que inicia uma cascata e a seam.
Coordenadas e IDs específicos existem só no diagnóstico, nunca na regra candidata.

**Vaca, pixel (267,641): a continuação era excluída da lista de destinos.**
No controle, a origem 14744, área 18, cor média #D4D4D5, se junta ao trecho
14528, área 28, #D0D0D0. Ambos são finos. O trecho resultante, de 46 pixels,
se junta a 13922, inicialmente área 79/perímetro 76. A cadeia termina numa
camada de contorno preservada; o pixel final é RGBA (209,208,210,255).

Em `barrier`, o destino fino 14528 não é elegível; a origem é distribuída
9/9 entre os grandes vizinhos 2 e 5980. Suas cores médias são #FDFDFD e
#FDFCFC: nem o teste de mesmo ID nem o de igualdade exata reconhece a ligação.
O pixel acompanhado vira (253,253,253,255). Logo, a hipótese de continuidade
espalhada por vários clusters foi confirmada nesse trecho, sem novo limiar cromático.

**Linhas, pixel (164,138), imagem 384×384: efeito indireto de quatro pixels.**
Antes das linhas, a origem 3866, área 576, é dividida em 572 pixels para o
retângulo coral e quatro para o fundo. A média inteira do fundo muda de 255
para 254. Isso inverte uma comparação quase empatada do backend: a borda
1542, #899EB4, originalmente prefere azul (distância RGB L1 289) ao branco
(290); com o fundo alterado, passa a preferir o fundo (287). Seus 584 pixels
vão para ele, em vez do núcleo azul 1830. Não é Delta E do pós-processamento.

Uma ablação controlada desativou **somente** a divisão de 3866, mantendo o
restante de `barrier`: o pixel da linha voltou de (253,254,254,255) para
(67,100,135,255), igual ao controle. Isso confirma o efeito causal; não torna
o SVG inteiro idêntico. `--skip-source` exige contexto e modo experimental,
não participa dos candidatos gerais ou das comparações de aceitação.

Artefatos em `outputs/backend-investigation/open-context-expanded`,
`open-context-candidates` e `open-context-ribbon`; a ablação ficou em
`open-context-expanded/thin-lines/skip-first-3866.*`.

### Proteções experimentais comparadas

O patch `visioncortex-0.8.10-open-strokes.patch` vem depois dos três anteriores.
Todos os candidatos mantêm as condições de folha ativa, área > speckle²,
destinos ligados, cobertura total e a proteção `barrier` já existente.

- `chain`: veta a divisão quando o destino preferido original também é fino
  (perímetro igual à área). Sozinho só adia parte das perdas: alguns apoios de
  contorno têm poucos pixels interiores e passam a ser considerados sólidos.
- `ring`: veta a divisão de uma origem que forma barreira fechada. Detecta
  furos do complemento 4-conectado, usando componentes 8-conectados e número
  de Euler por células 2×2. Custo proporcional à área da origem, sem aumentar
  raio de busca ou inundar uma imagem inteira. Recupera as bordas das linhas.
- `open`: combina os dois. Rejeitado: permite formar o anel misto da seam e
  depois protege esse anel, devolvendo a franja original. Um furo não é,
  isoladamente, prova de detalhe legítimo.
- `ribbon2` / `ribbon`: combinam `ring` com um veto de continuação mais seletivo.
  A origem deve ser alongada segundo seus segundos momentos, independentemente
  da orientação. Comparam razões de desvio-padrão principal 2:1 e 4:1
  (autovalores 4 e 16). O destino original deve ter área pelo menos igual à
  origem e menos pixels interiores do que a área dela. Assim, um apoio de
  contorno com alguns pixels interiores não é confundido com uma região ampla.

Os números 2/4 são hipóteses geométricas comparadas, não valores universalmente
validados. Não foi adicionado limiar de cor, mudança de média, quantização,
Delta E, preenchimento compensatório, watershed ou ajuste de spline.

### Ganhos confirmados

`ribbon` (4:1) recuperou os trechos das duas laterais da vaca, confirmados
visualmente e por uma medida local independente. O seletor diagnóstico conta
pixels cinza do controle (canais entre 180 e 245, amplitude <6), nas janelas
especificadas em `tools/open_stroke_audit.py`; não é regra de produção.

| Região da vaca | Pixels cinza no controle | Perdidos por `barrier` | Perdidos por `ribbon` |
| --- | ---: | ---: | ---: |
| Lateral esquerda, (230,500)–(310,750) | 476 | 275 | 0 |
| Lateral direita, (990,500)–(1075,750) | 484 | 260 | 0 |

Essa retenção local não significa igualdade global: a vaca passa de 5557 para
918 pixels com diferença RGB >8 em relação ao controle. Volta a 43 caminhos e
oito cores, mas ainda não é idêntica. Cubo: 4466→3583 pixels diferentes; robô
limpo: 4321→1861; Perflex: 91→91. São medidas de mudança, não de fidelidade.
Mickey, robôs ruidosos, losangos e estrela continuam visualmente idênticos ao controle.

Em `thin-lines-384-phase0.5`, `ring` e `ribbon` geram **SVG bruto idêntico ao
controle**. A área perdida nas ROIs `line2`/`line4` volta de 291/295 px² para
zero. A ponte de 96px, os contornos fechados de 192px e os casos anteriores
continuam nos testes; não se declarou consertada a perda que já existia no controle.

### Limites e novas regressões: ainda não aprovado

Foram repetidos os 54 casos controlados e as 12 entradas anteriores. Todos os
controles nativos foram exatos; os 36 SVGs de produção permaneceram byte a byte
iguais. Os 54 SVGs `barrier` também foram comparados aos da rodada anterior,
sem mudança. Cobertura alpha zero/não zero preservada em todas as variantes.

| Variante | Casos reprovados entre 54 |
| --- | ---: |
| `barrier` | 10 |
| `chain` | 7 |
| `ring` | 9 |
| `open` | 6 |
| `ribbon2` | 6 |
| `ribbon` | 6 |

`open` e `ribbon2` devolvem a franja original; menor contagem não significa
melhor resultado. `ribbon` mantém coral indevido zero nas seis segmentações,
mas no SVG a franja permanece e a silhueta piora:

| Seam, fase 0,5 | Coral controle | Coral `barrier` | Coral `ribbon` | Erro máximo controle/`barrier` | Erro máximo `ribbon` |
| --- | ---: | ---: | ---: | ---: | ---: |
| 96 | 96 | 5,0625 | 5,375 | 0,7071 | 1,25 |
| 192 | 183,25 | 10,0625 | 10,3125 | 0,7071 | 1,75 |
| 384 | 363,375 | 20,125 | 20,625 | 0,7071 | 3 |

Áreas em px² e distâncias em pixels da entrada. As fases zero continuam sem
coral externo. O ganho nas linhas não autoriza essa piora de silhueta.

Reprovações restantes de `ribbon`: `arcs-192-phase0`; três seams na fase 0,5;
`thin-neck-192-phase0.5` (erro máximo, não perda da ponte); e
`curved-stroke-384-phase0` (área perdida 368,125→368,1875 px²). Não relaxar
o gate para aprovar essa diferença pequena. A melhoria nas junções não
compensa outras falhas.

Os logs já delimitam a próxima comparação: na seam 192 fase 0,5, `ribbon`
veta as origens 196→499, 273→502 e 1024→502 por `elongated_support`. As duas
origens seguintes crescem para 304 pixels, em vez das partições anteriores.
Não foi provado qual veto produz cada erro geométrico. A origem ser alongada
não demonstra que o destino represente a continuação do mesmo traço.

### Verificação, reprodução e decisão

Relatórios finais: `ribbon-geometry`, `ribbon-counterexamples`, `ribbon-stress`
e `ribbon-regressions`, todos sob `outputs/backend-investigation`.
`open-final-audit.json` registra hashes dos relatórios, retenção nas ROIs,
controles, cobertura e as reprovações. As pastas `open-*` anteriores guardam
a rodada sem as duas opções `ribbon`.

Os ensaios completos usaram `target-open-ribbon`, SHA256
`6c6d981e070b82e8057e85e68ea39211b2bc2d56f205900d018b61c7e3cefec7`.
A sonda final acrescenta só a ablação opcional, em `target-open-ablation`, SHA256
`774f4892b70f8ba001c448845ea09acf15f491adeb33ce2d4f7e3393245cc044`.
O fonte final foi reconstruído offline em `open-final-source-check`, idêntico
à árvore compilada após normalizar quebras de linha. O pacote Python instalado
não foi substituído.

**71 testes passaram**, incluindo 14 integrações WASI opcionais. Cobrem controle
nativo, observador sem efeito, recuperação das linhas, teste independente do
furo pelo complemento 4-conectado, desativação com filtro zero e ablação causal.
O gate de `ribbon` continua retornando exit 1. Nenhum candidato foi promovido.

**Próximo incremento:** decompor os três vetos da seam, confrontando o ganho
nas linhas/vaca com a piora da silhueta. Testar se o destino é de fato um apoio
alinhado/contínuo, não apenas uma região com poucos pixels interiores. Fazer
ablação por operação antes de implementar nova regra; não ajustar o fator 4
às imagens, nem avançar para spline enquanto a partição ainda causa regressões.
Se a proteção por trecho for necessária, compará-la com o veto completo em
experimento limitado, preservando todos os controles atuais.

Produção intacta; sem commit ou push.

## 2026-09-10 — Ablação dos vetos e geometria do apoio

### Conclusão desta continuação

O alongamento da origem sozinho realmente protegia associações geométricas
indevidas. Exigir alongamento do destino (`support`) ou da união origem/destino
(`union`) removeu a piora da silhueta das seams, mantendo as linhas recuperadas
e os dois contornos laterais da vaca. **Nenhuma das duas regras está aprovada:**
ambas voltam a perder detalhes nas três junções em fase 0,5. A franja residual
do SVG também permanece. São critérios globais de forma, não prova de
continuidade local ou de alinhamento das tangentes.

### Ablação causal, antes dos novos candidatos

`tools/continuity_ablation.py` executa as oito combinações dos três vetos
observados em seam-192-phase0.5, além dos comparadores nativo e `barrier`.
`--bypass-veto-sources` cancela **somente** `elongated_support`, não a divisão:
reavalia a proteção de anel e mantém os vetos axiais, cobertura e ligação ao
destino. Exige contexto, modo exatamente `local-guard-ribbon`, IDs positivos e
nenhum `skip-source`. O ambiente herdado é limpo antes da sonda. Esses IDs são
exclusivos do diagnóstico da fixture, nunca condições dos candidatos.

| Vetos desligados | Erro máximo da silhueta (px) | Coral externo no SVG (px²) |
| --- | ---: | ---: |
| Nenhum (`ribbon`) | 1,75 | 10,3125 |
| 196 | 3 | 0 |
| 273 | 1,75 | 10,3125 |
| 1024 | 1,75 | 10,0625 |
| 196 + 273 | 0,7071 | 10,3125 |
| 196 + 1024 | 0,7071 | 10,0625 |
| 273 + 1024 | 1,75 | 10,0625 |
| 196 + 273 + 1024 | 0,7071 | 10,0625 |

Desligar os três reproduz o SVG bruto de `barrier`. Retirar só 196 zera o coral,
mas piora a silhueta e fragmenta a região coral em quatro componentes no render.
Portanto não existe uma contribuição independente e aditiva de cada veto.
Os pares com 196 removem a deformação medida; mudar apenas 1024 reduz parte do
coral, mas não corrige o máximo. Cobertura raster completa em todas as ablações.

`support_context` registra coordenadas da origem e do destino antes da decisão,
limitadas a 4096 por região; listas maiores são explicitamente incompletas.
Uma PCA independente em Python mede as coordenadas únicas, sem interferir na
decisão Rust. Na execução `ribbon` da seam:

| Associação | Razão do destino | Razão da união | Ângulo entre eixos |
| --- | ---: | ---: | ---: |
| 196→499 | 3,076 | 2,530 | 74,60° |
| 273→502 | reta exata | 3,058 | 90° |
| 1024→502 | 3,058 | 2,530 | 74,43° |

Razões são de desvios-padrão principais, não de autovalores. `ratio: null` nos
relatórios com região linear significa variância transversal zero. O booleano
`elongated4` continua explícito. O terceiro estado depende dos merges anteriores;
sem o veto 273, a união de 1024 tem razão aproximadamente 3,0 e ângulo 90°.

### Duas hipóteses mínimas comparadas

O quinto patch, `visioncortex-0.8.10-continuity.patch`, adiciona:

- `local-guard-support`: todas as condições de `ribbon`, mais destino com
  razão principal ≥4:1;
- `local-guard-union`: todas as condições de `ribbon`, mais união das coordenadas
  de origem/destino com razão principal ≥4:1.

Reutilizam o fator 4 existente, sem ajustá-lo às imagens. A união deduplica
coordenadas, inclusive se o destino tem camadas. Os dois critérios consideram
o destino inteiro: não medem a tangente apenas no ponto de contato. Anéis,
vetos axiais, cobertura e caminhos de quatro vizinhos continuam protegidos.
Não houve ajuste de cor, Delta E, watershed, raio de busca ou spline.

`union` rejeita os três apoios da seam. `support` ainda aceita inicialmente
273→502, apesar do ângulo reto: duas regiões alongadas não são necessariamente
alinhadas. As cascatas diferentes terminam na mesma geometria das seis seams,
exatamente igual ao SVG bruto de `barrier` para os dois candidatos.

### Ganhos mantidos e regressões

Foram repetidos **54 casos controlados e 12 imagens anteriores**, com nativo,
`barrier`, `ribbon`, `support` e `union`. Os comparadores anteriores continuam
idênticos; os 36 SVGs de produção permanecem byte a byte iguais. Todas as divisões
passam em cobertura e ligação ao destino; nenhum candidato cria pixels alpha
zero onde havia cobertura nas 12 amostras. Isso não garante preservar detalhes.

- Seam fase 0,5: erro máximo volta de 1,25/1,75/3 px para **0,7071 px**, nos
  tamanhos 96/192/384. Coral segmentado zero; coral no SVG ainda
  **5,0625/10,0625/20,125 px²**. Fases zero permanecem sem coral externo.
- Vaca: os **535 pixels cinza** perdidos por `barrier` nas duas ROIs continuam
  preservados. Os 12 SVGs brutos dos candidatos são idênticos aos de `ribbon`,
  inclusive vaca, robôs, cubo e detalhes separados. A vaca mantém 43 caminhos,
  oito cores e 918 pixels RGB diferentes do controle; não é igualdade global
  com o original. Os contornos também foram inspecionados visualmente.
- `thin-lines-384-phase0.5`, a ponte `thin-neck-96-phase0`, os dois contornos
  `curved-stroke-192` e as 12 pontas/diagonais seguem exatos em relação ao controle.
- Nos 54 casos, `support` e `union` produzem 52 SVGs brutos idênticos. As duas
  diferenças são thin-lines-96/192 fase 0,5, no retângulo coral: `union` reduz
  área ausente global de 179→151,5 e 434→378,5 px², mas aumenta área excedente;
  o erro XOR e o máximo permanecem iguais. Não significa recuperar as linhas
  mais finas que o próprio controle já perde.

**Regressão que impede selecionar qualquer uma das duas regras:**

| Triple-junction, fase 0,5 | Área ausente na ROI diagonal, controle/`ribbon` | `support` / `union` |
| --- | ---: | ---: |
| 96 | 0,125 px² | 17 px² |
| 192 | 0,125 px² | 33,75 px² |
| 384 | 0,125 px² | 67,25 px² |

Também piora o número de componentes azuis no render, respectivamente
16→21, 16→23 e 15→24. A região central chamada `junction` não perde cobertura;
é a **diagonal da fixture de junção** que piora. O contexto novo não autoriza
afirmar uma causa por operação antes da próxima ablação.

Em 192 fase 0,5, o contexto mostra:

1. 500→739 forma uma continuação quase vertical legítima (união 537:1),
   preservada pelos três modos;
2. 272→501 acrescenta um topo perpendicular: destino 548:1, união 3,018:1;
   `support` protege, `union` não;
3. em `support`, a origem 739 depois encontra esse destino em L; destino
   3,018:1, união 1,402:1. A proteção de alongamento não é aplicada.

Isso delimita os próximos estados a decompor. Um critério global que corrige a
seam também pode alterar a cadeia que preservava a diagonal de uma junção.

| Variante | Casos reprovados entre 54 |
| --- | ---: |
| `barrier` | 10 |
| `ribbon` | 6 |
| `support` | 9 |
| `union` | 9 |

As nove falhas são arcs-192-phase0, três seams fase 0,5, thin-neck-192-phase0.5,
três triple-junction fase 0,5 e curved-stroke-384-phase0. O gate não foi relaxado.
Não há vencedor apto a integração: `union` é mais coerente para testar a forma
da união, mas não demonstra superioridade geral e não resolve continuidade local.

### Artefatos, verificação e próximo incremento

Tudo sob `outputs/backend-investigation`:

- `continuity-ablation-final/report.json`: oito combinações e controles;
- `continuity-{geometry,counterexamples,stress,regressions}/report.json`:
  baterias completas, SVGs, segmentações e renders;
- `continuity-context/report.json`: seam, junção e vaca, com SVG/RGBA observados
  iguais aos da execução sem contexto;
- `continuity-final-audit.json`: comparadores, cobertura, ROIs, gates e hashes;
- `continuity-source-check`: reconstrução offline dos cinco patches, fonte
  idêntico ao compilado após normalizar quebras de linha.

Binário final: `target-continuity-candidates/wasm32-wasip1/release/chromapath-backend-probe.wasm`,
SHA256 `d677ee60f7c299d0ef0de2ab1cc55d459e2e3f552f11d87ce92b12271a6b8147`.
A primeira ablação em `continuity-ablation` usou um binário somente diagnóstico,
anterior aos candidatos; foi repetida com o final em `continuity-ablation-final`,
com todos os SVGs idênticos. Não misturar o hash preliminar com o final.

**86 testes passaram, incluindo 21 integrações opcionais Rust/Node.** Os 15
novos verificam argumentos/isolamento do ambiente, observador sem efeito,
PCA independente, três vetos, linhas e filtro zero. Testes verdes validam a
instrumentação; `support` e `union` continuam reprovados no gate de qualidade.

Próximo incremento delimitado: decompor a cadeia 500/739/272/501 da junção,
usando as decisões da seam como contraste, antes de formular proteção **local
do trecho de contato**. Comparar um trecho protegido com veto da origem inteira,
sem preservar indiscriminadamente todo apoio em L/U ou reduzir o fator 4 para
fazer a fixture passar. Não abrir spline enquanto partições ainda pioram
detalhes/cobertura/silhueta. A estratégia espacial tem ganhos parciais reais,
mas sua viabilidade sem regressões ainda não foi demonstrada.

Fechamento em **14/09**, após a interrupção por limite de uso: os 86 testes
passaram novamente (21 integrações); a auditoria repetida em
`continuity-final-audit-20260914.json` é idêntica à anterior. Hash do binário,
fonte reconstruído e ausência de alterações em produção foram reconferidos.
`next-steps.md` e o README da sonda agora refletem esse ponto; não foi iniciada
a ablação das junções nem alterado o critério de aceitação.

Produção intacta; sem commit ou push.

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

## 2026-09-23 — Reamostragem do mesmo subtrecho físico

**Conclusão: a medição geométrica de uma curva fixa é estável; o ajuste que
gera a curva não é. Ainda não há base suficiente para um custo de partição.**
Nada foi incorporado a `src/`, ao Rust de produção, a `find_splice_points` ou
a `retract_handles`. Esta rodada não criou seletor nem threshold.

### Método e correspondência física

`tools/splice_resampling_audit.py` selecionou **29 subtrechos**: seis trechos
que atravessam os cortes perdidos nas seams de 96/192/384, variações de
`thin-neck` e `triple-junction`, Mickey, `arcs`, `curved-stroke`, Cubo mágico,
vaca, Logo Perflex e small-regions-clean. Para cada um, preservou pontos
inicial/final e gerou: original, ponto médio em toda aresta, inserção não
uniforme em arestas alternadas, cinco pontos na aresta mais longa, pontos dos
dois lados do maior giro, remoção de pontos rigorosamente collineares quando
possível, e uma redução alternada **aproximada**, analisada à parte. Cada
variante foi ajustada nos dois sentidos. Foram **330 ajustes**, **292** deles
com polilinha fisicamente idêntica (incluindo originais); o maior desvio
geométrico entre variantes exatas foi `5,7e-14 px`.

Um binário Rust isolado em `tools/fit_sampling_probe/` chama exatamente
`flo_curves::Curve::fit_from_points(..., 10.0)` da fonte 0.8.10 e devolve
**todas** as curvas brutas. Os controles originais conferiram exatamente com
os traces salvos (diferença máxima **0**). A auditoria distingue o fit
completo da curva que `visioncortex` efetivamente consome; esta última usa
somente os controles da primeira curva mesmo se o ajustador retornar mais de
uma. Nenhuma proteção posterior de controles foi aplicada na sonda.

A correspondência usa comprimento de arco normalizado `s`, com âncora e
sentido derivados do ciclo físico. Nos **457 contornos × dez representações**
dos 54 controlados e 12 reais, posição física + `s` teve **zero divergências**.
Nas **234 perturbações exatas** dos subtrechos, o evento de maior giro ficou
no mesmo ponto; a maior diferença de `s` foi `3,4e-16`. Pontos inseridos em
arestas retas têm giro zero e não deslocaram o evento. Os trechos reduzidos
por descarte alternado não são equivalentes: chegaram a **12,25 px** de
diferença física e, portanto, não entram no teste de invariância.

### Métricas contínuas e convergência

Cada curva e polilinha foi amostrada por **comprimento de arco físico**.
Foram medidos desvios máximos e RMS nos dois sentidos, desvio dividido pelo
arco físico, posição `s` do erro máximo, comprimentos/direções das tangentes
e giro total. A comparação 512→1024 amostras mudou o máximo em até
**0,00252 px** e o RMS em até **0,00993 px** nos 29 originais. Nos quatro
trechos-chave, 1024→2048 mudou o máximo em até `0,000079 px`. Portanto o
efeito de 7–31 px das seams não vem da resolução do diagnóstico.

Mantida **a mesma curva**, o erro bidirecional máximo variou no máximo
`5,7e-15 px` entre reamostragens exatas e `5,7e-14 px` sob reversão. A
normalização pela menor aresta falhou: no Mickey um mesmo ajuste foi de
0,25 para 1,27 apenas por inserir pontos; na seam esquerda de 192 px foi de
10,74 para 53,69 ao subdividir apenas o chanfro curto. O erro físico e a
razão pelo comprimento de arco permaneceram iguais nesses exemplos.

### O que muda ao refazer o ajuste

Com a **mesma polilinha física**, recalcular o Bézier alterou o erro máximo
em até **30,41 px**; **64/234** perturbações exatas mudaram mais de 1 px.
Na seam esquerda de 192 px, o erro era **15,19 px** com três pontos. Inserir
um ponto médio também na lateral longa o reduziu a **0,74 px** com cinco;
inserir dois pontos apenas no chanfro curto produziu **os mesmos cinco
pontos**, mas conservou **15,19 px**. Posição do canto (`s=0,00928`), giro
total de 45° e direção da tangente inicial ficaram invariantes. O comprimento
do primeiro controle caiu de **50,67 para 2,53 px** quando a lateral longa
ganhou amostra; sem essa amostra permaneceu 50,67 px. A diferença é o peso
das amostras na regressão, não uma mudança de geometria ou evento.

O código de `flo_curves` parametriza por comprimento de corda, resolve os
controles por mínimos quadrados sobre **os pontos presentes** e verifica erro
nesses pontos. Pontos collineares adicionais não mudam a curva de entrada,
mas mudam as equações e os pontos em que o erro é testado. Isso explica a
sensibilidade acima; a métrica curva↔polilinha apenas a revela. Há ainda um
segundo mecanismo discreto: `flo_curves` divide a entrada em blocos de no
máximo **100 pontos**. A vaca passou de 63→125 pontos e um `curved-stroke`
de 53→105, fazendo uma curva virar duas em **oito** variantes com percurso
considerado. Elas foram analisadas separadamente; comparar só a primeira
curva com o trecho inteiro seria inválido. Na reversão, o fit completo dessas
variantes chegou a mudar **2,95 px**; a curva fixa não mudou. Não atribuir
essa diferença a `retract_handles`, que ficou desligado e não foi modificado.

### Seams contra controles legítimos

Nos seis trechos problemáticos das seams, o desvio máximo bruto dividido
pelo arco físico ficou entre **0,0946 e 0,1022**. A auditoria ampla dos
**5.822 segmentos canônicos** com ≥3 amostras nos 66 casos encontrou máximo
**0,0516** (Cubo mágico). Nos trechos selecionados, `triple-junction`, vaca
e Cubo mágico tiveram aproximadamente **0,018–0,032** no ajuste original.
Portanto a medida por arco separa os **ajustes originais** sem depender da
menor aresta. Entretanto, ao inserir amostras na lateral longa da mesma seam,
o ajuste melhora e deixa de ser outlier, mesmo sem mudar a polilinha. Isso é
uma propriedade do **ajuste resultante**, não uma classe fixa de vértices.
Nenhum limite numérico foi transformado em regra de corte.

**Decisão:** hipótese de métrica física sustentada para avaliar uma curva
*dada*, mas **inconclusiva como custo de partição futura** enquanto o fitter
for sensível à distribuição e ao limite de 100 amostras. Menor próximo teste:
comparar, só na sonda, um ajuste com amostras equalizadas por arco que
preserve explicitamente os vértices de evento, e tratar a transição de bloco
separadamente. Repetir os casos legítimos e as seams antes de cogitar um
seletor global. `arcs-192-phase0` e `curved-stroke-384-phase0` continuam
falhas independentes; nenhuma integração ou commit foi feita.

Artefato: `outputs/backend-investigation/splice-resampling-audit/report.json`.
Validação final: **129 testes Python** (integrações ativas), **131 testes
Rust + 2 doctests** e build/teste da sonda Rust isolada passaram. As **12
imagens reais** foram novamente processadas pela produção; os **36 SVGs de
produção** continuaram byte a byte idênticos à baseline. O novo experimento
não gera SVG e, por isso, não recebeu um gate de silhueta/topologia atribuído
a ele. Nenhum arquivo em `src/` ou na fonte Rust de produção foi alterado.

## 2026-09-24 — Eventos restritos, pontos adaptativos e validação independente (sonda)

**Decisão: não aprovar uma candidata para SVG completo nem para produção.**
Esta rodada cruzou eventos físicos obrigatórios com pontos opcionais do fit,
sem mudar cortes, Rust, `src/` ou `curvature-back`. `tools/splice_joint_event_audit.py`
comparou seis conjuntos (`all`, extremos de giro, contato exato, união de
extremos+contato, pico de mudança de regime e nenhum) nos **130 subtrechos**
selecionados dos **54 casos controlados + 12 imagens reais**. A proposta
adaptativa escolhe o ponto médio do maior intervalo de arco físico e só o
aceita quando o erro contínuo bidirecional curva↔polilinha cai. Limite
experimental de **80 amostras** deixa 20 de folga até a fronteira conhecida
de 100 pontos; não é parâmetro novo do produto. A validação reservada usa
área perdida+adicionada de um traço rasterizado a **4×** e **não participa**
da escolha. Ela ainda é apenas um proxy de linha local, não silhueta SVG
preenchida, componentes ou furos.

Preservar todos os eventos foi viável em **128/130** subtrechos (dois com
82 vértices ficaram fora): erro de escolha melhorou em 16, não piorou em
nenhum; contudo o raster independente melhorou em **24, piorou em 7 e ficou
igual em 97**. Com extremos+contato, todos os 130 couberam (máximo de 20
pontos), mas o erro contínuo melhorou/piorou em **54/45**, enquanto o raster
melhorou/piorou/empatou em **44/72/14**. Só contato deu **17/98/15** no
raster; nenhum evento, **17/99/14** e perdeu 62 contatos. O mesmo conjunto
geométrico pode, portanto, reduzir a métrica do seletor e deformar o desenho.

Na seam esquerda 192, manter o contato/canto e acrescentar uma amostra na
lateral longa em `s=0,50464` altera o controle responsável pelo extravasamento:
erro **15,187→0,756 px**, divergência raster **4574→316**. A tentativa
seguinte, `s` na posição física `(0,38,75)`, elevaria erro **0,756→3,568**
e raster para **4307**, então foi recusada. Na `triple-junction` 384, os
seis pontos obrigatórios preservam erro **4,011 px** e raster **4512**;
inserir `(0,76)` na cauda reta elevaria erro para **9,620 px** e raster
para **5403**, também recusado. Porém reduzir a junção a três pontos de
extremos+contato causa erro **7,518 px** e raster **4794**. O canto de
ambos é estrutural; o efeito da amostra extra depende do conjunto e do
trecho que recebe o ajuste. O raster sem eventos às vezes parece melhor,
mas elimina a garantia de contato/canto, logo não autoriza essa ablação.

`tools/splice_vertex_rescue_audit.py` testou uma segunda hipótese: manter
extremos+contato obrigatórios e oferecer **cada vértice físico omitido**
como amostra opcional, além do ponto médio do maior vão. A decisão continua
usando apenas o erro contínuo; o raster é medido depois. Em 130 trechos,
**13.306 ajustes candidatos**, todos couberam (máximo **37 pontos**), erro
contra o original melhorou/piorou em **95/2**, e raster melhorou/piorou/
empatou em **83/23/24**. As pioras contínuas foram
`arcs-384-phase0.5:c4:s10` (**0,29→0,36 px**) e
`inclined-neck-192-phase0.5:c1:s25` (**0,32→0,53 px**); neste último, a
divergência raster subiu **191→454** a 4× e **777→1851** a 8×. Também
pioraram `small-regions-clean:c1:s55` (**+220** pixels a 4×; **+793** a
8×) e `Mickey_Mouse:c8:s63` (**+17** a 4×; **+48** a 8×). O candidato
salva a seam e melhora a `triple-junction` 384 de erro **4,011→3,947 px**
e raster **4512→4466**, mas transfere erros para outras junções/curvas.

Nos dois `curved-stroke-384` com **82 vértices não collineares**, o seletor
restrito pôde usar **31/29 amostras**: erro **1,437→0,739** e
**1,754→1,044 px**, raster **3664→1999** e **5474→3906**. Há 80 giros
pequenos de mesmo sinal em cada um, sem quina natural demonstrada. Isso é
evidência de que nem todo vértice original precisa ser obrigatório para o
*fit local*, não prova que um Bézier represente corretamente toda a silhueta
final ou que a curva de 384 esteja resolvida. Lacunas da polilinha amostrada
frente à física original: **0,843/0,336 px**. Em uma checagem local a 8×,
ambos melhoraram, mas a regressão do pescoço inclinado também persistiu.

### Invariância de representação desta sonda

`tools/splice_joint_representation_audit.py` confrontou **457 contornos ×
dez representações** (cinco origens × dois sentidos). Conjuntos físicos
de eventos `all`, extremos, pico de regime e nenhum, mais o primeiro ponto
adaptativo, tiveram **zero divergências**. Em 130 trechos, reindexar e
inverter os polígonos vizinhos também produziu **zero divergências** na
classificação de contato. Isso verifica posições físicas, não o SVG final.
Inserções collineares exatas não alteraram o esqueleto/eventos nos 130.

Uma diferença forward/reverse restante apareceu após empatar dois vãos
iguais: escolher `np.argmax` selecionava o primeiro vão *na lista*, que
mudava com o sentido. A sonda agora desempata pela coordenada física do
ponto médio. Nova execução direta e inversa (cada uma com 13.306 ajustes)
deu **zero diferenças nos conjuntos físicos finais dos 130 trechos**. Isto
não corrige nem declara invariante o ajustador ou o pipeline de SVG.

Artefatos: `outputs/backend-investigation/splice-joint-event-audit/report.json`,
`representation.json` e `outputs/backend-investigation/splice-vertex-rescue-audit/`
(`report.json`, `report-reverse.json`). O primeiro relatório conjunto foi
gerado antes do desempate físico; a nova equivalência direta/inversa se
refere aos dois relatórios de resgate. **Não houve gate de SVG experimental**:
as **23 regressões locais independentes** já reprovam a candidata.
Validação: **135 testes Python, 131 Rust, 2 doctests**; as 12 imagens de
produção foram reprocessadas, e os **36 SVGs** ficaram byte a byte iguais
à baseline. Sem commit/push.

**Próximo menor experimento:** explicar por que pontos opcionais que reduzem
erro máximo aumentam área/contato em junções reais; comparar medidas
independentes de cobertura e restrições topológicas antes de aceitar um
conjunto de amostras. Não usar a própria métrica de escolha como aprovação.
Tratar separadamente o caso de curva longa se a geometria exigir mais de um
Bézier. Só uma candidata que passe essas contraprovas locais deve seguir
para SVG/renders completos dos 54+12 casos.

## 2026-09-24 — Taxonomia e ablação de eventos com orçamento finito (sonda)

**Conclusão: nenhum conjunto mínimo universal de eventos foi demonstrado.**
A hipótese de que a regressão da `triple-junction` vinha de preservar todos os
vértices foi **parcialmente refutada**: mesmo sem preservar vértice interno,
forçar 24 pontos piora esse trecho. O principal mecanismo é a redistribuição
das amostras que entram nos mínimos quadrados, e não só o número de eventos
marcados. Nenhum seletor/custo/threshold entrou na produção.

`tools/splice_event_budget_audit.py` conservou os 29 trechos da rodada anterior
e acrescentou, deterministicamente, um trecho de maior giro e um longo por
caso ainda não representado: **130 subtrechos dos 66 casos** (54 controlados,
12 reais). Todas as variações de seam, `triple-junction`, `thin-neck`,
`inclined-neck`, `arcs`, `curved-stroke` e casos reais ficaram no catálogo.
Isso é uma sonda representativa, **não** a ablação individual dos 5.822
segmentos. O registro contém posição física/`s`, sinal e módulo do giro,
giros vizinhos, comprimentos e razão de arestas, distância por arco aos
vértices vizinhos e distância a outros contornos. Contato exato com outro
contorno é só um **proxy** de junção, não uma prova de ownership/topologia.

### Taxonomia física e comparação causal

Nos 130 trechos há **2.256 vértices internos**: 476 extremos locais de
`|giro|`, 182 coincidências exatas com outro contorno e **nenhuma mudança
interna de sinal**. Assim, “somente mudança de sinal” equivale a “nenhum
evento” neste conjunto; não é um discriminador útil dentro desses trechos já
partidos. Os tipos observados são: (a) quina terminal de contato; (b) pontos
de progressão quase collinear antes de uma quina; (c) amostras de curva suave
de mesmo sinal, sem quina isolada. Não se pode chamar (b) de descartável só
porque seu giro é pequeno: ele ainda influencia o fit.

Na seam esquerda de 192 px, o contato está em `s=0,00928`, giro `-0,785398`
rad, arestas **1,414/151 px** (razão **106,77**), seguido de reta longa. Na
`triple-junction-384-phase0:c3:s10`, o contato principal está em `s=0,3127`,
giro `+0,784840` rad, arestas **44,53/152 px** (razão **3,41**); antes dele
há três pontos de progressão com giros `0,000024/0,000076/0,000170` rad.
Ambos são contatos e ambos giram aproximadamente 45°: contato ou giro sozinho
**não** separam as classes. Entre 96/192/384, a seam mantém 45° e sua razão
de arestas cresce **53,03/106,77/214,25**; na junção o canto principal
aproxima-se de 45° e a razão permanece aproximadamente **3,4–4,1**. Os
giros diminutos da progressão diminuem com a escala, mas não são todos
dispensáveis para o ajuste original.

Ablação **sem pontos de preenchimento**: a seam com canto preservado mantém
três pontos e erro **15,187 px**; removê-lo deixa dois pontos e erro numérico
**0,99 px**, mas elimina a quina física obrigatória do conjunto, portanto não
é solução. Na junção de 384, os seis pontos originais erram **4,01 px**.
Remover isoladamente o primeiro ponto minúsculo dá **3,95 px**; remover o
segundo dá **4,37**, o terceiro **6,15** e o canto principal **19,11 px**.
Em 100 combinações exaustivas de pequenos subconjuntos de seam/junção, ao
exigir o contato, a junção 384 atingiu **3,95 px** com os vértices `{2,3,4}`;
em 96/192 a preservação de todos os vértices foi a melhor das combinações
comparadas frente ao ajuste original (**1,20/2,57 px**). Não apareceu um
subconjunto mínimo que se transfira automaticamente entre escalas.

O teste causal de **uma só amostra adicional** esclarece a regressão. Na seam
192, o ponto médio da lateral longa `(0,76,5)` muda o primeiro controle de
`(-34,83,35,83)` para `(-0,70,1,70)` e reduz o erro **15,187→0,756 px**;
um segundo ponto já o sobe para **3,568 px**. Na junção 384, inserir o ponto
médio da longa reta final muda o segundo controle de `(0,153,15)` para
`(0,98,30)` e piora **4,011→9,620 px**. Os vários pontos anteriores já
representavam a aproximação curva ao canto; a amostra adicional dá peso
indevido à cauda reta. Logo, a premissa “preservar o canto da junção é
prejudicial” era incorreta: seu canto é necessário; **preencher a entrada
indiscriminadamente** é prejudicial.

### Orçamentos, trechos longos e candidatos rejeitados

Foram comparadas classes “todos”, “nenhum”, extremos de giro, mudanças de
sinal, união das duas, maior assimetria de arestas e contato exato, com
orçamentos totais **8/24/48/80**, além de evento puro sem preenchimento.
Os eventos obrigatórios entram primeiro; pontos restantes dividem o maior
intervalo de arco físico. Se os eventos excedem o orçamento, a sonda registra
**inviável**, sem eliminá-los silenciosamente. O teto 80 é apenas uma
contraprova com **20 pontos de margem** para a fronteira de 100, não um valor
proposto para produção. Foram **9.418 fits** nessa matriz.

Para “todos”, 8 pontos foram viáveis em **39/130** trechos, 24 em **101/130**,
48 em **121/130** e 80 em **128/130**. Entre os viáveis, comparados ao fit
original com tolerância diagnóstica de `0,01 px`, o orçamento 24 melhorou
19 e piorou **34**; o 80 melhorou 24 e piorou **37**. “Somente extremos” sem
preenchimento melhorou 37, piorou **62** e ficou estável em 31. “Somente
contato” também não generaliza. Nenhuma dessas classes isoladas é uma regra
segura. Todos os fits executados ficaram abaixo de 90 pontos; o teto evitou
cruzar 100, mas **não** demonstrou uma estratégia geométrica suficiente.

Dois `curved-stroke-384` tinham **82 vértices obrigatórios** sob “todos” e
não cabem em 80. São curvas suaves, com 80 giros pequenos de mesmo sinal e
sem mudança de regime claramente pontual. Uma grade de 80 sem eventos deu
**1,45 px** contra **1,44 px** do original num deles, e **1,77** contra
**1,75 px** no outro. Isso sugere que muitos vértices são amostras de curva,
não eventos obrigatórios; ainda não prova que 80 é suficiente para a
silhueta final. Nos segmentos originais auditados, nenhum chegava a 90;
no **contorno inteiro**, a rodada anterior mostrou 179/457 acima de 100 ao
preservar tudo com grade 24. Não há evento natural de subdivisão já
demonstrado nessas curvas suaves, portanto nenhuma partição global foi feita.

Como contraprova do preenchimento forçado, uma sonda **piloto**, ainda com
*todos* os eventos preservados, propôs um ponto no maior intervalo e o
aceitou somente quando o erro físico bidirecional estritamente caiu. Com
teto 80, ela cobriu **128/130** trechos; os dois de 82 ficaram explicitamente
fora. Em 39 trechos aceitou pelo menos um ponto (68 no total), em 16 houve
melhoria >0,01 px e nenhum piorou **segundo a própria métrica usada para
aceitar** — isto é esperado por construção, não evidência independente de
qualidade visual. As seis seams resegmentadas melhoraram: esquerda de
96/192/384 foi **7,23→0,66**, **15,19→0,76** e **31,11→0,69 px**; as
`triple-junction` regressivas mantiveram **1,20/2,57/4,01 px**, rejeitando
o primeiro preenchimento proposto. A rasterização *local de linha central*
a 4× na seam 192 foi de **578/626** pixels perdidos/adicionados para
**105/103**; na junção 384 permaneceu **793/683**. Não é silhueta preenchida
nem gate de SVG completo. O máximo final foi **73 pontos** nos 128 trechos,
sem aproximação a 100. O piloto **não** escolhe um conjunto mínimo de
eventos e não resolve os dois trechos longos; é hipótese de orçamento, não
candidata de produção.

### Representação, direção e limite da evidência

Nas inserções collineares exatas dos **130 trechos**, vértices físicos,
classes diagnósticas e entradas com orçamento foram equivalentes: zero
divergências. Nos **457 contornos × dez representações**, posição/`s`,
extremos e mudanças de sinal dos eventos tiveram zero divergências sob
âncora/direção geométrica. O proxy de contato com *outros* contornos ainda
não recebeu uma auditoria própria sob reindexação desses outros contornos.
No piloto dirigido, erro forward/reverse diferiu no máximo `1,1e-13 px`;
três trechos retos de `inclined-neck` mudaram controle em até **0,403 px**,
mas o lugar geométrico da reta mudou só `4,5e-15 px`. Isso **não refuta** a
diferença de 1,166 px da grade anterior nem prova invariância do fit/fill no
pipeline completo: são entradas e alocações diferentes. `retract_handles`
ficou desligado e não explica estas comparações.

**Decisão:** taxonomia e ablações esclarecem seam versus junção, mas a
escolha mínima de eventos continua **inconclusiva**. O piloto de orçamento
monotônico é promissor apenas na sonda local; não avançar ainda para o gate
SVG 54+12. Menor próximo teste: combinar subconjuntos físicos que retêm
contato/quina com alocação adaptativa em *mais de uma classe de junção*, e
usar um critério de validação independente da métrica que escolhe os pontos;
incluir os dois trechos de 82 pontos e testar se requerem divisão geométrica
real. Só então auditar SVG preenchido, componentes e furos. Não mexer em
`find_splice_points`, `curvature-back`, `flo_curves`, `retract_handles` ou
produção. `arcs-192-phase0` e `curved-stroke-384-phase0` continuam falhas
independentes.

Artefatos ignorados pelo Git: `outputs/backend-investigation/splice-event-budget-audit/`
(`report.json`, `subsets.json`, `pilot-80.json`). Validação final desta rodada:
**133 testes Python** com integrações, **131 testes Rust + 2 doctests**;
as 12 imagens de produção foram reprocessadas e os **36 SVGs** conferiram
byte a byte com a baseline. `git diff --check` não encontrou erro de espaço
(apenas avisos normais de LF/CRLF). Nenhuma mudança em `src/` ou no Rust de
produção. Sem commit/push.

## 2026-09-24 — Entrada canônica por arco e fronteira de 100 pontos (sonda)

**Decisão: normalizar a entrada resolve a dependência de inserções collineares,
mas esta variante não está aprovada como regra geral.** Nada foi conectado ao
pipeline, aos cortes ou ao Rust. `tools/splice_canonical_sampling_audit.py`
consome os mesmos 29 subtrechos da auditoria anterior. Remove somente pontos
collineares dentro de `1e-9 px`, cria uma grade de comprimento de arco com
8/24/64 posições e reinsere **todos** os vértices fisicamente não collineares
como eventos obrigatórios. O número de amostras final pode exceder a densidade
nominal; não há novo limiar de quina nem escolha de cortes. Ajusta com o
`flo_curves` bruto, tolerância 10, sem `retract_handles`.

Foram **724 fits** na sonda. Nas quatro variantes de inserção exata dos 29
trechos, as entradas canônicas correspondentes foram idênticas: **zero**
divergências; controles coincidiram exatamente no confronto direto e a maior
diferença numérica do erro recalculado foi `8,9e-15 px`. Sob inversão, a grade
se inverte fisicamente, mas o próprio fit ainda variou até **1,166 px** de
erro: invariância da amostragem não implica invariância do ajustador/fill.
Nos contornos fechados de **54 controlados + 12 imagens reais**, os **457
contornos × dez representações** deram zero diferenças das entradas canônicas
após fixar apenas para a sonda âncora e direção geométricas. Isso verifica a
representação nesses dados, não um seletor de cortes nem os SVGs finais.

Na seam esquerda de 192 px, o fit original de três pontos erra **15,187 px**.
Cinco pontos com amostra na lateral longa dão **0,744 px**; cinco concentrados
no chanfro curto mantêm **15,187 px**. Com evento preservado, as densidades
8/24/64 geram 9/25/65 pontos e erros **0,874/1,015/1,010 px**: as duas
variantes de cinco pontos agora dão rigorosamente a mesma entrada. Sem
preservar o canto, a mesma grade dá **0,936/2,736/6,657 px** e mantém um
controle inicial longo. Portanto equalizar pontos **sem** o evento não é
suficiente. Nas seis seams resegmentadas, as densidades testadas melhoraram o
erro original, mas em 96 px ainda deixaram cerca de **3,16–3,21 px**; em
192 px cerca de **0,87–1,02 px** e em 384 px **1,43–1,76 px**. O erro
normalizado pela escala não é constante entre 96/192/384.

Os controles legítimos impedem uma promoção: comparando cada densidade com o
fit original nos 29 trechos, em 8 houve **6 melhorias/8 pioras/15 estáveis**;
em 24, **8/10/11**; em 64, **9/10/10** (margem de 0,01 px). No
`triple-junction-384-phase0:c3:s10`, o erro subiu de **4,01** para
**8,82/9,58/9,83 px**. `triple-junction-192-phase0:c3:s10` subiu de
**2,57** para **5,40/5,62/5,68 px**. Portanto corrigir a seam apenas
redistribui o erro em junções genuínas. A comparação rasterizada local foi
feita como **linha central a 4×**: na seam esquerda de 192, pixels perdidos/
adicionados frente à linha física passaram de **578/626** para **543/544**;
em `triple-junction-384-phase0:c3:s10`, de **793/683** para **898/753**.
Esse proxy confirma a direção oposta dos efeitos locais, mas não é uma
silhueta preenchida nem mede componentes ou furos de um SVG completo.
Não há SVG final experimental deste candidato, pois nenhuma regra foi ligada
à cadeia geométrica. Este gate visual/topológico **continua pendente**.

### O segundo mecanismo: bloco de 100 pontos

Foi fixada a **mesma polilinha física** da seam de 192 px e apenas alterado o
número de amostras uniformes para 98, 99, 100, 101 e 102, nos dois sentidos.
O `flo_curves` cria blocos começando nos índices 0 e 100, de até 100 pontos;
bloco com menos de dois pontos é descartado. Com **101**, o último ponto
fica num bloco unitário descartado: o último endpoint retornado ficou a
**1,524 px** do endpoint real no sentido direto e **1,494 px** no inverso.
Com **102**, retorna duas curvas. O `visioncortex` consome somente os
controles da **primeira**, mas usa o endpoint do trecho inteiro: nesse exemplo,
o erro consumido foi **1,511 px** direto e **0,974 px** inverso, enquanto o
fit completo inverso errou **0,054 px**. Os resultados dependem da ordem,
mesmo sem mudar geometria nem evento. Em 24 pontos nominais, **179/457**
contornos fechados já ultrapassam 100 ao conservar todos os vértices; em 64,
dois dos 29 subtrechos representativos ultrapassaram 100. A grade não garante
um único bloco nem custo/complexidade estável.

**Próximo experimento mínimo:** estudar, ainda fora da produção, um conjunto
*restrito e justificado* de eventos geométricos/topológicos a preservar, com
amostragem e limite de pontos tratados juntos. A preservação indiscriminada
de todas as pequenas curvas causa regressões; retirar o canto físico causa
novamente a seam. Não ajustar `curvature-back`, `find_splice_points`,
`retract_handles` ou o limite de 100 para mascarar os sintomas. Exigir
primeiro melhora simultânea de seam e `triple-junction`, estabilidade por
direção e nenhuma transição indevida de bloco; só depois ligar uma candidata
ao gate de 54+12 SVGs/renders, silhueta/topologia.

Artefato: `outputs/backend-investigation/splice-canonical-sampling-audit/report.json`.
Passaram **131 testes Python** com integrações, **131 Rust e 2 doctests**.
As 12 imagens reais foram reprocessadas pela produção e os **36 SVGs
continuaram byte a byte idênticos** à baseline. Não houve commit/push.

## 2026-09-23 — Triagem de evento local circular e qualidade de ajuste

Esta continuação **não criou um novo seletor de cortes**. A hipótese testada
foi se uma descrição física local do vértice poderia fornecer candidatos
independentes do índice inicial e do sentido de percurso, e se a menor aresta
adjacente seria uma escala suficiente para julgar o ajuste de um trecho.
Nenhum threshold de `curvature-back` foi alterado.

### Invariância do descritor, não da partição

Para cada vértice do contorno suavizado, a sonda offline comparou a posição
física, o módulo do giro e os comprimentos menor/maior das arestas adjacentes.
A comparação foi feita como multiconjunto por coordenada, não por índice.
Nos **457 contornos dos 66 casos** (54 controlados e 12 reais), as **dez
representações** (cinco inícios em cada sentido) deram **zero divergências**.
Dois contornos degenerados de `curved-stroke-384` têm um único ponto `(0,0)` e
giro indefinido; registrar `NaN` como valor ausente, e não como chave numérica,
eliminou 18 falsas divergências de comparação. Isso prova a estabilidade do
**descritor local** nesses dados, mas não prova que uma seleção de cortes baseada
nele preserve geometria, silhueta ou topologia.

O produto simples `|giro| × (aresta maior/aresta menor)` **não** identifica uma
classe exclusiva de chanfros problemáticos: há **60.017 vértices** finitos,
**101** com escore >=40 em **29 casos**; os maiores incluem `triple-junction`,
`thin-neck`, `inclined-neck` e `seam`. O valor 40 foi apenas uma consulta de
distribuição, não um threshold proposto. Giro e contraste de comprimento
podem priorizar uma auditoria, mas não autorizam corte por si só.

### Contraprova do limite pela menor aresta

Nas 814 cúbicas canônicas de três amostras, o desvio dirigido máximo da curva
à polilinha dividido pela menor aresta foi **0,132**; nos três chanfros
esquerdos das seams resegmentadas foi **5,11 / 10,74 / 22,00** nas escalas
96/192/384. Isso parecia separar os tripletos resegmentados problemáticos
(os três direitos são retraídos posteriormente e ficaram em 0,35–0,44).
Porém a auditoria ampliada para os **5.822 segmentos canônicos com >=3
amostras** encontrou **oito** com razão >1, em `triple-junction`, `vaca` e
`Cubo mágico` (máximo **2,72**); nenhum chegou a 5. Alguns têm 26–63
amostras: a menor aresta depende da densidade de amostragem e não representa,
sozinha, a escala de todo o trecho. Assim, “desvio > menor aresta” **não é uma
regra global segura**. Os segmentos marcados podem ser bons ou ruins
visualmente; esta triagem não os alterou nem presumiu correção.

### Decisão desta triagem

O requisito geométrico é preservar eventos físicos ao percorrer o ciclo e
impedir que uma curva atravesse a escala local do detalhe que o corte deveria
isolar, sem punir trechos longos apenas por conterem amostras densas. Uma
partição circular guiada por qualidade precisa avaliar **trechos candidatos**
de modo simétrico à reversão, localizar qual subtrecho causa desvio e cobrar
qualquer corte adicional contra a complexidade/continuidade. Ainda não há
custo ou limite validado para isso. Não se implementou `find_splice_points`
novo, nem se repetiu o gate de render das âncoras `lex`/`max-turn` já
reprovadas. A dependência posterior de `retract_handles` permanece separada.

**Estado: inconclusivo para um novo seletor; sem promoção.** O próximo teste
mínimo é auditar o erro dirigido por **subtrecho local**, em várias densidades
de amostra do mesmo contorno, antes de propor uma partição do ciclo; então
repetir 10 representações, 54+12 renders e os gates de silhueta/topologia.

Auditoria reproduzível: `tools/splice_local_event_audit.py` lê os traces
salvos e gera `outputs/backend-investigation/splice-local-event-audit.json`.
Passaram **126 testes Python** com as integrações WASM ativas (incluindo dois
testes novos do diagnóstico), **131 testes Rust** e **2 doctests** da fonte
experimental existente. Os **36 SVGs de produção** foram recalculados e
comparados byte a byte com a baseline: todos idênticos. O controle anterior
com a flag de splice desligada conserva 66/66 SVGs e RGBA exatos; como esta
rodada não criou seletor nem SVG experimental novo, não há novo resultado de
render 54+12 ou de topologia que possa ser atribuído ao descritor.
`arcs-192-phase0` e `curved-stroke-384-phase0` seguem falhas independentes.

## 2026-09-23 — Qualidade dos cortes das seams e reversão do fit

**Conclusão: hipótese geométrica sustentada; nenhuma regra nova aprovada.**
Esta rodada não substituiu `find_splice_points`, não mudou thresholds nem
alterou Rust/produção. Foram criadas somente auditorias Python da sonda e
atualizada a documentação. As 54 entradas controladas e 12 reais já salvas
continuam sendo o contexto; não se confundiu estabilidade de cortes com
qualidade do ajuste nem com a dependência posterior de direção.

### O que os dois cortes antigos isolavam

Nas três `seam-{96,192,384}-phase0.5`, o **contorno 2** da região branca tem
oito cortes no seletor original e seis em `lex` ou `max-turn` antes da âncora
posterior. Os dois pontos perdidos são os cantos entre um pequeno chanfro de
45° e uma lateral longa: `(0,1)` e `(76/152/304,1)` em coordenadas locais.
Eles não isolavam uma inflexão: ambos separam duas **arestas retas com escalas
muito diferentes**. O giro no vértice é 0,7854 rad, sem troca de sinal.
As nove sondas com as proteções posteriores e as nove sem elas preservaram
exatamente o RGBA segmentado; a mudança é posterior à segmentação.

No baseline, cada lado do canto entra como um segmento independente de duas
amostras. O ajuste é exatamente uma reta; erro máximo de curva para polilinha
é ~0. Sem os cortes, cada lado vira uma cúbica de **três amostras** que tenta
representar, de uma só vez, o chanfro de 1,414 px e a parede de 75/151/303
px. `fit_from_points` retorna uma única curva, não há descarte de uma segunda.

| Escala | Razão entre as arestas esquerdas | Arco/corda | Desvio das amostras à corda | Curva à polilinha, máximo / RMS esquerdo | Máximo direito após `retract_handles` |
| --- | ---: | ---: | ---: | ---: | ---: |
| 96 | 53,0 | 1,0054 | 0,99 px | 7,23 / 4,72 px | 0,49 px |
| 192 | 106,8 | 1,0027 | 0,99 px | 15,19 / 9,95 px | 0,55 px |
| 384 | 214,3 | 1,0014 | 1,00 px | 31,11 / 20,44 px | 0,62 px |

As medidas são distâncias aproximadas do Bézier amostrado à polilinha de
entrada (128 amostras para a comparação com controles; 2.048 para os detalhes
das seams). Normalizadas pelo tamanho, as perdas do lado esquerdo são
0,0753/0,0791/0,0810: o mecanismo persiste nas três escalas. Já a distância
**das amostras à curva** é só 0,038/0,021/0,016 px. A cúbica passa pelos
três pontos e, entre eles, sai muito da borda. Por isso erro medido somente
nas amostras, razão arco/corda próxima de 1 e desvio da corda de ~1 px
**não** capturam o defeito.

No exemplo de 192 px, o trecho `(1,0) → (0,1) → (0,152)` gera controles
`(1,0), (-34,83;35,83), (0;101,33), (0;152)`. A direção da tangente inicial
acompanha o chanfro, mas seu comprimento é **35,83 vezes** o da primeira
aresta. O arco mede 152,414 px contra uma corda de 152,003 px. Esse controle
externo produz o abaulamento de 15,19 px. A proteção
`retract_handles` não atua desse lado; no canto simétrico direito ela colapsa
os dois controles em `(152,1)` e limita o desvio. A âncora posterior recupera
o corte direito, deixando **sete** cortes no SVG final da variante, mas não
recupera o esquerdo. Isso explica por que a regressão renderizada persiste.

`tools/splice_triplet_survey.py` examinou os traces canônicos dos **66 casos**:
8.857 segmentos, dos quais 814 têm três amostras. Nesses 814, a maior razão
entre arestas adjacentes foi **3,61** e o maior desvio dirigido da curva à
polilinha foi **0,371 px** (mesmas 128 amostras); nenhum tinha a combinação
53–215 e 7–31 px vista nas seams resegmentadas. Há quatro tripletos canônicos
com giro entre 0,7 e 0,9 rad e todos têm desvio ≤0,371 px. Assim, **giro de
45° isoladamente não distingue** bom/ruim. A combinação mensurável de
comprimentos de arestas muito desiguais com alto erro dirigido do ajuste é
promissora, mas os 66 casos não provam um limiar universal. Não foi criada
função de custo nem regra global.

### Primeiro ponto de divergência ao inverter o percurso

`tools/splice_direction_audit.py` comparou `forward:zero` e `reverse:zero` do
`thin-neck-192-phase0.5`, `seam-192-phase0.5` e Mickey, com cortes canônicos
e as regras posteriores desligadas. Polígono, amostras físicas, conjuntos de
cortes e subtrechos de amostras foram equivalentes; a sequência em cada
subtrecho foi exatamente invertida. O winding de todos os contornos mudou
de sinal, como esperado.

Os controles brutos às vezes mudam de coordenada por parametrização, mas o
**lugar geométrico de todas as curvas brutas** permaneceu equivalente dentro
de ~`1e-13` px. A primeira diferença **geométrica**, portanto, ocorre em
`retract_handles`, antes dos comandos SVG/fill. Sua decisão compara somente
os sinais dos ângulos `DAB` e `ABC`; essa comparação é dirigida e escolhe
outra extremidade após reversão. No chanfro esquerdo de 192 px, os ângulos
passam de `(-2,363; -1,274)` rad (sem retração) para `(3,135; -0,489)` rad
(retração). Os controles colapsam em `(0,1)` no percurso inverso. No canto
direito acontece o oposto: o percurso normal recolhe os controles em
`(152,1)`, o inverso não. A diferença entre as curvas finais desses dois
trechos chega a **15,22 e 15,33 px**.

No total, há quatro segmentos da seam com diferença geométrica final >0,05
px; em Mickey são 51, máximo 0,949 px; no `thin-neck`, nenhuma supera 0,05
px (máximo 0,0248), embora 22 pixels de render mudem. A mudança textual dos
comandos SVG e do winding não é, por si, a causa principal: uma ablação que
inverteu **somente** a ordem/direção dos mesmos subpaths cúbicos, conservando
exatamente sua geometria e ordem de camadas, produziu **zero pixels RGB >8**
de diferença nos três casos. O SVG usa o fill-rule `nonzero` padrão. Não se
afirma que winding jamais importe em outros SVGs; nestes três casos, a
primeira divergência causal é a proteção assimétrica dos controles.

### Validação e decisão

As duas âncoras invariantes continuam reprovadas pelas seams, triple-junctions
e casos descritos no checkpoint abaixo; não foram retestadas como se fossem
novas soluções. Os traces das **54 controladas + 12 reais** foram auditados,
incluindo todas as fases/escalas de `thin-neck`, seams, triple-junctions e
Mickey. O comparador salvo mantém 54/54 SVGs controlados e 12/12 reais
canônicos exatos com a nova flag de cortes desligada; o controle de 66
SVGs/RGBA também permanece exato. Nesta rodada passaram **124 Python
(integrações ativas, incluindo dois novos testes de diagnóstico), 131 Rust
e 2 doctests**; a verificação de produção confirmou **36
SVGs byte a byte iguais** à baseline. `arcs-192-phase0` e
`curved-stroke-384-phase0` continuam falhas independentes, não resolvidas.

**Hipótese sustentada para o próximo experimento:** tratar candidatos a corte
como delimitadores de eventos de direção **e de escala das arestas**; avaliar
o segmento resultante pelo desvio dirigido entre curva e polilinha, não
somente pelo resíduo nos pontos ou pelo giro acumulado. Antes de selecionar
uma partição circular, verificar se essa medida resiste à densidade de
amostragem, à escala e a curvas legítimas nos demais casos; manter o número
de segmentos e a topologia sob controle. O segundo problema requer uma
investigação separada de uma retração de controles geometricamente simétrica
à reversão; nenhum ajuste foi aplicado agora.

Artefatos em `outputs/backend-investigation/`: `seam-splice-quality{,-core}`,
`splice-triplet-survey-v2.json`, `splice-direction-audit-v3.json`,
`winding-only-probe-v2` e `seam-splice-production-check`. Ferramentas novas:
`tools/seam_splice_quality.py`, `tools/splice_triplet_survey.py`,
`tools/splice_direction_audit.py`, `tools/reverse_svg_winding_probe.py`;
testes: `tests/test_splice_diagnostics.py`.
Sem integração, commit ou push.

## 2026-09-23 — Cortes circulares: invariância comprovada, qualidade reprovada

**Decisão: as duas implementações testadas foram rejeitadas; nada foi promovido.**
Esta rodada tratou apenas a seleção de cortes de `find_splice_points`. Não
ajustou `curvature-back`, não investigou as causas de `arcs` ou `curved-stroke`
e não alterou `src/` nem a configuração pública. A instrumentação nova está
atrás de `CHROMAPATH_SPLICE_MODE=lex|max-turn` na cópia Rust isolada.

### Causa exata da dependência

`find_splice_points` calcula o giro assinado em cada vértice do ciclo, mas
percorre a lista do índice zero ao último. O primeiro sinal inicializa
`is_angle_increasing`; não há comparação circular explícita com o último
estado. `angle_disp` também começa em zero no índice zero e é zerado a cada
corte por mudança de sinal ou por atingir 45°. Portanto o corte anterior e a
fase do acumulador mudam se a lista for rotacionada. Inverter a sequência troca
o sinal dos giros e qual extremidade de uma transição é visitada primeiro.
O número/distribuição de amostras afeta onde o acumulado cruza 45°; nos casos
com zero ou um corte, o fallback do ajustador escolhe os índices `0` e/ou
`len/2`, outra dependência da representação. Não é um defeito da fórmula de
curvatura isolada.

Uma regra geral precisa decidir cortes por pontos **físicos** do ciclo, com
fase e orientação derivadas da geometria ou com uma partição circular sem
início privilegiado; preservar transições/trechos que sustentam o ajuste, não
somente igualar contagens. Também precisa respeitar o sentido/fill dos
contornos internos e manter a qualidade do fit Bézier.

### Experimentos e métricas

`tools/circular_splice_audit.py` reproduziu exatamente os cortes do Rust em
**4.570 execuções de contorno** (457 contornos × dez representações), sem
divergência da sonda e sem ciclos geometricamente diferentes. Foram usados os
cinco inícios `zero/one/quarter/half/last`, para frente e invertidos, nos
66 casos salvos: 54 controlados (incluindo todos os `thin-neck`, seams e
triple-junctions) e 12 reais (incluindo Mickey).

| Seleção dos cortes | Contornos instáveis entre 457 | Contornos com cortes físicos alterados vs canônico atual |
| --- | ---: | ---: |
| Algoritmo atual | 327 (em 60 dos 66 casos) | — |
| Âncora lexicográfica + orientação geométrica | 0 | 194 |
| Âncora de maior giro absoluto + orientação geométrica | 0 | 168 |
| Duas extremidades de cada mudança de sinal + giro acumulado | 0 | 320 |

Nas duas primeiras alternativas, a fonte experimental normaliza a orientação
pela área assinada, escolhe uma âncora geométrica, executa o acumulador antigo
e mapeia os cortes ao índice original. O fallback de zero/um corte também foi
ancorado no ciclo normalizado. Área nula, contornos autointersectantes e
empates geométricos continuam sem garantia geral além destes 457 contornos.
A terceira foi apenas uma triagem offline:
marcar as duas extremidades da mudança de sinal evita escolher um lado pelo
sentido de percurso, mas acrescenta muitos cortes e **ainda** elimina dois
cortes do contorno crítico das três seams de fase 0,5; não mereceu compilação
nem render completo. Invariância matemática, portanto, não equivale à escolha
de arcos adequada ao ajustador.

As duas âncoras foram compiladas e renderizadas nos **54 controlados e 12
reais**. Comparação com a baseline experimental `curvature-back` canônica:

| Variante | Renders controlados idênticos | Topologia controlada idêntica | Reais idênticos | Falhas no gate de 54 |
| --- | ---: | ---: | ---: | ---: |
| Maior giro | 30/54 | 48/54 | 1/12 | 7 |
| Lexicográfica | 26/54 | 48/54 | 1/12 | 7 |

Ambas falham nas três seams de fase 0,5: o contorno relevante passa de oito
para seis cortes, uma cúbica longa avança sobre a área azul e reaparece coral.
No tamanho 192, o máximo da silhueta sobe de **0,71 para 14,75 px** e o XOR
de **392,25 para 1.611,69 px²**; no 384, de **0,71 para 30,50 px** e de
**806,94 para 5.962,81 px²** (`max-turn`; `lex` chega a 5.964,12 px²).
Componentes/furos mudam também nas três triple-junctions de fase 0,5.
`max-turn` reprova ainda `arcs-192-phase0`, `arcs-192-phase0.5`,
`arcs-384-phase0` e `curved-stroke-192-phase0` por cobertura local; `lex`
reprova `arcs-96-phase0`, `arcs-384-phase0`, `arcs-384-phase0.5` e
`thin-neck-384-phase0` por cobertura/máximo. Não interpretar esses números
como solução das duas falhas antigas de `arcs-192-phase0` e
`curved-stroke-384-phase0`.

No alvo `thin-neck-192-phase0.5`, ambas preservam ponte/topologia e máximo
global 0,75 px, mas o XOR vai de **255,3125 para 255,875 px²** e 340 pixels
RGB diferentes (>8) ficam fora da ROI da junção. Em Mickey, mudam 1.400
(`max-turn`) ou 1.690 (`lex`) pixels RGB; só Logo Perflex permanece idêntica
entre as 12 reais. Assim, nem o alvo principal nem as imagens reais justificam
promover uma âncora.

Um teste Rust direto, com `curvature-back` e a âncora de quinas desligados
para isolar os cortes, usou `thin-neck-192-phase0.5`, `seam-192-phase0.5` e
Mickey em dez representações. Os conjuntos de pontos de corte são equivalentes
em **30/30**, em 43 contornos. Os renders são exatos em **15/30**: todos os
cinco inícios para frente, mas nenhum dos cinco invertidos (até 22, 42.947 e
4.401 pixels RGB diferentes, respectivamente). Logo, depois de estabilizar
os cortes, a ordem/direção do fit Bézier e/ou fill ainda exige investigação
separada. Não atribuir essa diferença residual a `find_splice_points`.

### Isolamento e próximo incremento

Com a nova flag **desligada**, 66 SVGs/RGBA da sonda são exatos, assim como
54/54 SVGs controlados e 12/12 reais do checkpoint experimental anterior. Os
**36 SVGs de produção** continuam byte a byte iguais à baseline. Passaram
**122 testes Python** (incluindo integrações opcionais), **131 Rust** e **2
doctests**. O patch experimental `visioncortex-0.8.10-circular-splice.patch`
foi reconstruído offline por `prepare.py`; os fontes `src/` reconstruídos
coincidem com os testados após normalizar quebras de linha. Binário isolado:
`target-circular-splice/wasm32-wasip1/release/chromapath-backend-probe.wasm`,
SHA256 `3374db84df64f8da1fb44cff70742269374e5629bb38bf77b3b1dea`.

**Próxima hipótese mínima:** medir, no contorno das seams que perde exatamente
dois cortes, o erro de cada arco/fit antes e depois e localizar o evento
geométrico que esses cortes delimitam. Só então testar uma partição circular
por eventos/trechos e qualidade do ajuste, sem escolher um índice canônico
arbitrário. A divergência remanescente sob reversão deve ser separada do
problema dos cortes e do fill de contornos internos. Nenhum threshold ou regra
específica de fixture foi proposto; `curvature-back` permanece experimental.

Artefatos: `circular-splice-offline-audit.json`, `circular-splice-{lex,max-turn}-`
`{controlled,real,compare.json}`, `circular-splice-direct-compare.json`,
`circular-splice-{disabled,canonical-compare,production}` e
`circular-splice-source-verified`, todos em `outputs/backend-investigation/`.
Sem commit/push.

## 2026-09-22 — Invariância de representação do `curvature-back`

**Conclusão: reprovado para o próximo gate; permanece somente experimental.**
Esta rodada não investigou as causas independentes de `arcs` e
`curved-stroke`. Ela alterou apenas a sonda isolada, depois da suavização e
antes da seleção dos cortes, para codificar o **mesmo ciclo de pontos** com
outro início ou direção. Máscara, polígono, suporte, cores e produção não
foram alterados. Foram testados os deslocamentos `zero`, `one`, `quarter`,
`half` e `last` nas duas direções no gate local; no gate amplo foram usados
`forward:{one,quarter,half,last}` e `reverse:{zero,quarter}`.

### Falha causal no alvo

No `thin-neck-192-phase0.5`, a decisão deveria mover sempre o mesmo ponto
físico `(105,75;42,375)` para o vértice original `(108;45)`. Ela ocorre em
`forward:{zero,one,quarter,last}`, mas **não** em `forward:half` nem em nenhum
dos cinco ciclos invertidos. O predicado isolado de déficit de curvatura é
invariante a translação, rotação, escala e reversão; sua integração com os
cortes não é.

A causa aparece antes de `curvature-back`, em `find_splice_points`. O giro é
acumulado linearmente a partir do índice zero e zerado após cada corte. Com o
início original, no ponto `(105,75;42,375)` o acumulado é **0,864188 rad** e
supera o limiar, criando o corte não original esperado. Com meia volta, o
mesmo ponto acumula apenas **0,712720 rad**; o limiar só é alcançado no ponto
seguinte `(104;39)`, com **0,924820 rad**. Esse ponto já é um vértice original,
portanto a precondição da reparação desaparece. Na direção inversa, a mudança
de sinal cria o corte em `(104;39)` antes de visitar a amostra intermediária;
além disso, o padrão dirigido “trecho de três pontos terminando na quina” fica
do lado oposto. Logo, os cortes físicos dependem da fase e a busca da regra
depende da direção.

Não foi acrescentada uma compensação. Corrigir isso exigiria tornar a
partição angular circular e tratar a vizinhança de contato sem direção — uma
mudança estrutural no ajustador inteiro, não um novo threshold local para fazer
o fixture passar.

### Disparos observados nos 66 casos

| Representação | Casos em que `curvature-back` disparou |
| --- | --- |
| `forward:zero` | `thin-neck-192-phase0.5` |
| `forward:one` | `thin-neck-192-phase0.5` |
| `forward:quarter` | `thin-neck-192-phase0.5`, `thin-neck-384-phase0` |
| `forward:half` | `thin-neck-96-phase0`, `thin-neck-384-phase0` |
| `forward:last` | `thin-neck-192-phase0.5` |
| `reverse:zero`, `reverse:quarter` | nenhum |

Assim, a regra tanto perde o alvo como passa a selecionar outros tamanhos/fases
sem mudança geométrica da entrada. Mickey, seams, triple-junctions e as demais
imagens reais não receberam diretamente uma edição de `curvature-back` nesses
modos; suas diferenças vêm da seleção/fase dos cortes e do fit anterior.

### Geometria e SVGs

No alvo, `forward:one` conserva o render canônico, apesar de o texto SVG mudar
por começar em outro ponto. As demais representações mudam o render:

| Representação | Pixels RGB >8 vs canônico | Fora da ROI da junção | XOR total | Máximo | Topologia estrutural |
| --- | ---: | ---: | ---: | ---: | --- |
| `forward:quarter` | 340 | 340 | 255,875 px² | 0,75 px | preservada |
| `forward:half` | 628 | 461 | 254,1875 px² | 0,75 px | preservada |
| `forward:last` | 431 | 431 | 255,8125 px² | 0,75 px | preservada |
| `reverse:zero` | 2.204 | 2.038 | 247,375 px² | 0,75 px | preservada no alvo |
| `reverse:quarter` | 2.387 | 2.221 | 255,125 px² | 0,75 px | preservada no alvo |

O canônico permanece em 255,3125 px² e máximo 0,75 px global/0,707 px no
círculo. Uma área total menor em alguns ciclos invertidos **não é ganho**: há
milhares de pixels deslocados fora da junção e a regra nem sequer dispara.

Todos os 54 SVGs mudam byte a byte quando o ciclo é reescrito, o que é esperado
para `M`/ordem/direção diferentes; a comparação relevante é o render. Casos
com render alterado, listados exatamente:

- `forward:one` (21): `arcs-96-phase0`, `arcs-96-phase0.5`,
  `arcs-192-phase0`, `arcs-192-phase0.5`, `arcs-384-phase0`,
  `arcs-384-phase0.5`, `seam-192-phase0`, `seam-384-phase0`,
  `thin-neck-96-phase0`, `thin-neck-96-phase0.5`, `thin-neck-192-phase0`,
  `thin-neck-384-phase0`, `inclined-neck-96-phase0`,
  `inclined-neck-96-phase0.5`, `inclined-neck-192-phase0`,
  `inclined-neck-192-phase0.5`, `inclined-neck-384-phase0.5`,
  `curved-stroke-96-phase0.5`, `curved-stroke-192-phase0`,
  `curved-stroke-192-phase0.5`, `curved-stroke-384-phase0.5`;
- `forward:quarter` (28): os seis `arcs`; `tips-384-phase0.5`;
  `diagonals-96-phase0.5`; `seam-192-phase0`, `seam-384-phase0`;
  `thin-neck-96-phase0`, `thin-neck-96-phase0.5`,
  `thin-neck-192-phase0.5`, `thin-neck-384-phase0`,
  `thin-neck-384-phase0.5`; `triple-junction-192-phase0`,
  `triple-junction-384-phase0`, `triple-junction-384-phase0.5`;
  `inclined-neck-96-phase0`, `inclined-neck-96-phase0.5`,
  `inclined-neck-192-phase0`, `inclined-neck-192-phase0.5`,
  `inclined-neck-384-phase0`; `curved-stroke-96-phase0.5`,
  `curved-stroke-192-phase0`, `curved-stroke-192-phase0.5`,
  `curved-stroke-384-phase0`, `curved-stroke-384-phase0.5`;
- `forward:half` (29): os seis `arcs`; `tips-192-phase0`,
  `tips-384-phase0`; `diagonals-192-phase0`; `seam-96-phase0`,
  `seam-192-phase0.5`, `seam-384-phase0.5`; `thin-neck-96-phase0`,
  `thin-neck-96-phase0.5`, `thin-neck-192-phase0.5`,
  `thin-neck-384-phase0`, `thin-neck-384-phase0.5`;
  `triple-junction-96-phase0`; `inclined-neck-96-phase0`,
  `inclined-neck-96-phase0.5`, `inclined-neck-192-phase0`,
  `inclined-neck-192-phase0.5`, `inclined-neck-384-phase0`,
  `inclined-neck-384-phase0.5`; `curved-stroke-96-phase0.5`,
  `curved-stroke-192-phase0`, `curved-stroke-192-phase0.5`,
  `curved-stroke-384-phase0`, `curved-stroke-384-phase0.5`;
- `forward:last` (21): os seis `arcs`; `thin-neck-96-phase0`,
  `thin-neck-96-phase0.5`, `thin-neck-192-phase0`,
  `thin-neck-192-phase0.5`, `thin-neck-384-phase0.5`;
  `inclined-neck-96-phase0`, `inclined-neck-96-phase0.5`,
  `inclined-neck-192-phase0`, `inclined-neck-192-phase0.5`,
  `inclined-neck-384-phase0.5`; `curved-stroke-96-phase0.5`,
  `curved-stroke-192-phase0`, `curved-stroke-192-phase0.5`,
  `curved-stroke-384-phase0`, `curved-stroke-384-phase0.5`;
- `reverse:zero` e `reverse:quarter` (47 cada): todos os seis `arcs`,
  `tips`, `diagonals`, `seams`, `thin-neck`, `triple-junction` e
  `inclined-neck`, mais cinco `curved-stroke` — todos exceto
  `curved-stroke-96-phase0`.

Os deslocamentos para frente preservam componentes e furos nos 54 casos. A
inversão muda a topologia estrutural em oito casos (`reverse:zero`): as três
seams fase 0,5 e `triple-junction-{96-phase0,96-phase0.5,192-phase0.5,
384-phase0,384-phase0.5}`. Em `reverse:quarter`, a lista é a mesma sem
`triple-junction-96-phase0`. Isso também comprova que inverter a ordem não é
uma ablação neutra para o ajustador/fill atual; ainda assim, a ausência total
de disparos de `curvature-back` confirma sua dependência direcional.

Nas 12 imagens reais, `forward:{one,half}` preserva apenas o render da Logo
Perflex; `forward:{quarter,last}` e os dois modos invertidos mudam as 12.
Mickey muda em todos os modos não canônicos, embora `curvature-back` não seja
acionado nele. Portanto essas mudanças não podem ser atribuídas à pequena curva
que motivou a rodada anterior.

### Gates e decisão

O gate canônico foi repetido com fonte reconstruída: os **54/54 SVGs** e os
**12/12 SVGs reais** são exatos aos relatórios anteriores. Permanecem somente
as duas reprovações preexistentes: `arcs-192-phase0` (máximo da silhueta) e
`curved-stroke-384-phase0` (cobertura local). Sob as representações alteradas,
o gate reprova respectivamente 6, 3, 4, 4, 13 e 13 casos; são instabilidades
novas da representação e não substituem/resolvem aquelas duas falhas.

Verificação final: **122 testes Python, 131 testes Rust e 2 doctests** passam;
66 SVGs/RGBA com flags desligadas continuam exatos; os **36 SVGs de produção**
permanecem idênticos. A fonte foi reconstruída offline pelo patch aditivo
`visioncortex-0.8.10-junction-representation.patch`; diferenças restantes de
fonte são apenas newline final em dois arquivos. Artefatos principais:
`junction-representation-{audit-local,broad-audit-v2,decisions-*,final-controlled,
final-real,production,disabled,source-final}` e os diretórios por representação
sob `outputs/backend-investigation`.

**Decisão:** a evidência é suficiente para afirmar que o `curvature-back`
atual **não está pronto para o próximo gate**. O ganho canônico continua real,
mas depende acidentalmente da fase/direção dos cortes. Próximo incremento:
investigar, separadamente e ainda na sonda, uma seleção circular de cortes e
uma descrição não dirigida da junção. Só então reaplicar o predicado de
curvatura e repetir toda esta matriz. Não promover nem ampliar a heurística.

## 2026-09-17 — Estabilidade de `junction-back` no thin-neck e no Mickey

**Somente sonda experimental.** Esta rodada não reabriu `arcs`, `curved-stroke`
nem a causa da perda da ponte. O contraponto que regredia era exatamente
`thin-neck-384-phase0.5`: `junction-back` elevava a área divergente renderizada
de **520,5625 para 521,75 px²** (+1,1875). A ponte e a topologia não mudavam;
os pixels diferentes estavam sobretudo na curva do círculo direito.

Os traces `junction-stability-trace` e `junction-stability-analysis-v5`
compararam polígono, amostras suavizadas, cortes, curvas e render. Nos três
casos abaixo, `junction-back` mantinha máscara, polígono e sequência de
amostras **idênticos**: movia só o corte que separa as cúbicas. Os valores de
coordenadas servem apenas ao diagnóstico, nunca à regra.

| Caso | Corte suave → vértice original (mundo) | Recuo na sequência | Aresta entre quinas de contato | Giro esperado no trecho terminal pela curva anterior / giro real da cúbica | Efeito de `junction-back` |
| --- | --- | ---: | ---: | ---: | --- |
| `thin-neck-192-phase0.5` | (124,75; 86,375) → (127; 89) | 1 amostra | 47 px | 0,486 / 0,212 rad | corrige a curva sem perder ponte |
| `thin-neck-384-phase0.5` | (143,191; 125,797) → (142; 123) | 1 amostra | 96 px | 0,203 / 0,247 rad | desloca área da borda; +1,1875 px² de XOR |
| Mickey (dois contornos afetados) | (146,609; 325,965) → (141; 339), no primeiro | 6 amostras | 11 px | 0,042 / 0,439 rad | altera uma curva interna sem ganho demonstrado |

No alvo, os controles da cúbica terminal recolhida coincidiam em `(104;39)`
no sistema local; depois do deslocamento, ficam distintos, aproximadamente
`(103,323;39,543)` e `(103,086;35,649)`. A âncora anterior muda de
`(105,75;42,375)` para `(108;45)` e a tangente de saída dessa curva passa de
`(-0,651;-0,759)` a `(-0,754;-0,657)`. O novo trecho parte com tangente
`(-0,651;-0,759)`, preservando a continuidade. No caso maior, o deslocamento
equivalente muda a borda onde a cúbica antiga **já acompanhava** o giro local;
portanto a condição anterior “duas quinas côncavas + controles recolhidos” era
necessária, mas ampla demais. Mickey também a satisfazia, embora seus contatos
sejam muito curtos e a âncora retroceda seis amostras: não representa a mesma
deficiência geométrica. Sem verdade vetorial para Mickey, a mudança é
**indeterminada visualmente**; o erro máximo do fit sobre as próprias amostras
passava de 0,473 a 0,674 px, e 34 pixels mudavam RGB >8. Isso não prova por si
só piora do desenho real, mas não justifica alterá-lo.

As tangentes deixam a distinção mais nítida: no 384, o final do arco anterior
`(0,392;0,920)` e o início terminal `(0,245;0,970)` já apontam quase na
mesma direção; o reposicionamento os aproxima ainda mais, mas piora a
referência renderizada. No Mickey, já eram praticamente iguais
`(0,427;-0,904)` e `(0,425;-0,905)`; movê-las perturba um detalhe sem lacuna
de tangente a reparar. Em ambos, os controles recolhidos deixam de coincidir
ao mover o corte, mas essa separação isolada não garante melhora. Os arrays
completos de pontos, controles, cortes, tangentes e pixels alterados estão no
relatório de análise; os cortes originais e todas as amostras são preservados
no trace para reproduzir cada comparação.

**Critérios avaliados e rejeitados antes de implementar outra variante.**
Escolher pelo erro do fit contra as amostras dá a
decisão inversa: o erro máximo cresce de 0,166→0,210 px no alvo que melhora
perante a referência, mas cai de 0,471→0,406 px no caso maior que piora.
Distância ao vértice, número de amostras recuadas ou comprimento da ponte
também seriam limiares ad hoc sem mecanismo suficiente; não foram codificados.

**Refinamento `curvature-back`.** Preserva todas as pré-condições de
`junction-back`, mas exige uma propriedade geométrica adicional: no arco
imediatamente anterior, calcula o giro assinado entre os vetores de entrada e
saída e o normaliza pelo comprimento percorrido; projeta esse giro no
comprimento da corda terminal. Só reposiciona o corte se a cúbica terminal
gira no mesmo sentido, porém **menos** do que essa continuação local sugere.
Não há threshold ajustado aos fixtures, ID, cor, nome nem coordenada fixa.
É uma hipótese de continuidade geométrica, não uma prova de que todo arco
deva ter curvatura constante.

Gate local em 4× e recortes 16× (`junction-curvature-gate`):

| Caso | Comparador anterior | `junction-back` | `curvature-back` |
| --- | ---: | ---: | ---: |
| Thin-neck 192 fase 0,5: XOR / máximo do círculo | 255,875 px² / 0,791 px | 255,3125 px² / 0,707 px | **255,3125 px² / 0,707 px**, SVG exato a `junction-back` |
| Thin-neck 384 fase 0,5: XOR | 520,5625 px² | 521,75 px² | **520,5625 px²**, SVG exato ao comparador |
| Mickey: alteração de render vs comparador | 0 | 57 pixels, 34 RGB >8 | **0**, SVG exato ao comparador |

As pontes mantêm a cobertura que tinham no comparador (no alvo, zero área
descoberta na ROI da ponte); cada círculo azul renderizado conserva **um
componente, nenhum furo**. O caso maior ainda tem 8,9375 px² descobertos na
ROI `neck`, já existentes antes de `junction-back`: este refinamento **evita a
regressão**, não corrige esse problema prévio. As seis SVGs das seams são
idênticas às do comparador anterior.

**Gate amplo após aprovação local:** nos 54 casos controlados, 53 SVGs são
byte a byte iguais ao comparador pré-`junction-back`; a única diferença é o
alvo 192, cujo SVG é idêntico ao `junction-back`. Em relação a `junction-back`,
53/54 são iguais; a única diferença é a restauração do 384. Todas as seis
variações de `thin-neck` foram medidas. O gate estrito permanece em **52/54**:
as duas reprovações preexistentes e independentes são `arcs-192-phase0`
(máximo da silhueta) e `curved-stroke-384-phase0` (cobertura local). Não foram
investigadas nesta rodada e não autorizam promoção à produção. As 12 imagens
reais têm SVGs idênticos ao comparador pré-`junction-back`; Mickey volta à
curva anterior. A vaca conserva a diferença já presente de 7 pixels RGB >8
perante `contact-tip`, sem diferença nova desta variante.

**Reprodutibilidade e isolamento:** patch aditivo
`tools/backend_probe/visioncortex-0.8.10-junction-stability.patch`, ativado
somente por `prepare.py --junction-stability` e `fit_variant="curvature-back"`.
Extração offline + cadeia de patches passaram novamente; o fonte reconstruído
difere do diretório de trabalho apenas por nova linha no fim de três arquivos.
Os seis SVGs brutos dos três casos locais, com e sem a variante, ficaram
byte a byte iguais entre builds; o hash do WASM muda com a localização da
fonte, não com esses resultados. **121 testes Python, 130 unitários Rust e
2 doctests passaram**; 66 SVGs/renders com flags desligadas e os **36 SVGs de
produção** permaneceram exatos. Artefatos: `junction-curvature-{local,gate,
full-verified,real-verified,disabled,production}`, `junction-curvature-final-build-local`
e `junction-stability-source-final` sob `outputs/backend-investigation`.

**Decisão:** o critério refinado parece estável e generalizável **dentro desta
bateria**, porque seleciona uma deficiência real de curvatura em vez do nome
ou tamanho do caso e elimina as duas mudanças sem benefício demonstrado.
Ainda é experimental: o gate global tem duas falhas anteriores, faltam
contraprovas adicionais de curvas/junções e invariância do pipeline completo
sob reversão do percurso (o cálculo local foi testado com rotação, escala,
translação e reversão). Não promover `junction-back` nem `curvature-back`.

## 2026-09-17 — Thin-neck: fase dos cortes e suporte do ajuste na junção

**Checkpoint mais recente. Somente experimento; nada promovido a produção.**
O objeto da investigação foi exclusivamente `thin-neck-192-phase0.5`.
Outras imagens só foram executadas depois de a candidata passar no gate local,
como regressão, sem tentar corrigir seus mecanismos. A correção das seams e o
modo cromático anterior não foram editados. Esta rodada usou `contact-tip`,
**sem ativar a hipótese cromática**; portanto seu gate de 54 não deve ser
confundido com o gate anterior de `contact-tip-color`.

### Cadeia causal comprovada

A instrumentação nova registra o polígono com suas quinas, cada giro e seu
acumulado, todas as amostras suavizadas, cortes, subconjuntos enviados ao
`flo_curves`, controles antes/depois de `retract_handles` e tangentes das
extremidades. Controle e `contact-tip` instrumentados reproduziram SVG e RGBA
salvos exatamente. A ablação que devolve apenas a ponta direita também foi
repetida, sem virar regra.

Coordenadas abaixo são **evidência**, não parâmetros do algoritmo. As listas
Rust do path azul são relativas ao retângulo do cluster: somar `(19,44)`
para obter coordenadas na imagem.

1. As duas pontas continuam azuis em `contact-tip`: `(72,69)` e `(120,69)`.
   No polígono, a borda superior da ponte muda de `(72,70)–(121,70)` para
   `(73,69)–(120,69)`. Na saída para o arco direito, `(122,60),(128,51)`
   passam a `(123,58),(129,50)`. As quatro quinas estruturais da ponte
   continuam marcadas: não é uma quina simplesmente esquecida.
2. `find_splice_points` percorre o contorno fechado, acumula rotação e zera o
   acumulado em cada corte. A mudança da entrada no arco muda a **fase de
   todos os cortes seguintes**. O primeiro corte superior do círculo muda
   de `(137,45)` para `(138.85546875,44.390625)`, depois os demais cortes
   se deslocam em cascata. O trecho inferior em discussão tem as mesmas
   amostras em ambos os casos; não recebeu pixels novos.
3. No controle, o corte inferior está em `(127,89)`; com as pontas, fica em
   `(124.75,86.375)`, uma amostra criada pela subdivisão, não um vértice do
   polígono. No ponto anterior `(127,89)`, o acumulado é só `36.320578°`;
   em `(124.75,86.375)`, chega a `49.514297°` e cruza o limiar existente
   de 45°. Esse corte vira uma âncora obrigatória da curva final.
4. A última cúbica até a junção passa de quatro amostras
   `[(127,89),(124.75,86.375),(123,83),(120,72)]` para somente as três
   últimas. A tangente inicial muda de `(-0.650791,-0.759257)` para
   `(-0.460317,-0.887755)`; a final permanece `(0.263117,0.964764)`.
5. Para essas três amostras, o fit produz controles
   `(121.250526,79.626014)` e `(123.333433,84.222589)`. O teste de
   cruzamento de `retract_handles` é acionado e **ambos** são recolhidos
   para `(123,83)`. No controle os controles são
   `(122.322690,83.543138)` e `(122.086162,79.649260)`, sem recolhimento.
   A amostra deslocada, agora âncora, também fixa o contorno perto do erro
   máximo renderizado `(124.5,86)`.

Logo, não basta dizer que um pixel contaminou a tangente do círculo: a
causa encontrada é **alteração da fase dos cortes → âncora de subdivisão
num trecho terminal com suporte curto → tangente diferente e controles
recolhidos**. O trecho problemático não cruza a quina para ajustar também
a reta da ponte. Todas as chamadas observadas ao fitter retornaram uma só
curva, descartando neste caso a hipótese de truncamento de múltiplas curvas.
Ordem de paths, fill-rule, cor e pós-processamento não mudam nessa correção.

### Candidatas pequenas testadas na sonda

O patch `tools/backend_probe/visioncortex-0.8.10-neck-fit.patch` acrescenta
`CHROMAPATH_FIT_TRACE` e três variantes opt-in. Metadados de vértices/quinas
do polígono acompanham a suavização, sem modificar as amostras.

- `support-join`: remove o corte de subdivisão antes de uma cúbica de três
  amostras com controles recolhidos que termina numa quina preservada.
  Melhora o máximo do círculo, mas aumenta a falta local na junção de
  `0.3125` para `0.875 px²`. **Rejeitada por trocar defeitos.**
- `support-back`: desloca somente esse corte para o vértice original
  anterior, sem atravessar o corte precedente; não move quinas de contato.
  Passa localmente, mas altera 13/54 SVGs e cinco renders reais perante
  a combinação anterior das seams. Há pioras de área: abrangência excessiva.
- `junction-back`: aplica o mesmo deslocamento **somente** quando a aresta
  seguinte é limitada por duas quinas originais côncavas relativamente à
  orientação do contorno. Distingue uma junção/gargalo de quinas convexas
  comuns. É a candidata preferida **ainda experimental**.

A regra não conhece círculos, cores, IDs, nomes de fixtures ou coordenadas.
No alvo, apenas o corte 68 é removido e o 67 é ativado. Polígono, pontos
suavizados e segmentação são idênticos a `contact-tip`; dois trechos cúbicos
adjacentes são reajustados, conservando as duas quinas da ponte e seus pixels.

| Variante | Falta na ponte (px²) | Máximo círculo direito (px, 4×) | Falta na junção direita (px²) |
| --- | ---: | ---: | ---: |
| Controle, fusão inteira | 21 | 0.750000 | 5.0625 |
| Contact-tip | 0 | 0.790569 | 0.3125 |
| Devolver ponta direita, diagnóstico | 4.125 | 0.750000 | 5.0625 |
| Support-join | 0 | 0.707107 | 0.8750 |
| Junction-back | 0 | 0.707107 | 0.0625 |

Todas essas versões têm um componente azul e nenhum furo; a candidata
preserva a conectividade círculo–ponte–círculo. O máximo global do alvo volta
a `0.75 px`; a divergência de área do círculo cai de `55.375` para
`54.6875 px²`. A largura aumentada da ponte já presente em `contact-tip`
não é corrigida: sua divergência continua `42 px²`, embora sem área faltante.
Em zoom, a âncora obrigatória deixa de marcar a pequena deformação inferior.
Checagem adicional do círculo em 8× e 16× confirma que não é apenas efeito
do gate de 4×: em 16× o máximo passa de `0.752600` para `0.707107 px`, e
o XOR local de `54.351563` para `54.074219 px²` (ROI de auditoria diferente
da medição em 4×). A métrica continua sendo distância em grade, não Hausdorff
vetorial exato.

### Validação ampliada, somente após passar no alvo

Comparador: `contact-tip` + as duas proteções existentes das seams, **sem**
regra cromática. `junction-back` mantém **52/54 SVGs exatamente iguais**.
Os únicos alterados são dois tamanhos de `thin-neck`:

- 192 px/fase 0.5: gate passa; divergência total `255.875 → 255.3125 px²`.
- 384 px/fase 0.5: máximo, cobertura das regiões e topologia não pioram,
  mas a divergência total sobe `520.5625 → 521.75 px²`. **Regressão de área
  registrada, não ocultada pela contagem de aprovações.** Não foi investigada
  como novo alvo nesta rodada.

O gate conservado fica em **2/54 reprovações**, ambas já existentes e não
alteradas (`arcs-192-phase0`, `curved-stroke-384-phase0`). Todas as seams,
inclusive as três corrigidas, têm SVG exatamente igual ao comparador.
Cobertura raster e segmentação permaneceram idênticas em 54/54.

Nas 12 imagens reais, **11/12 renders são exatos à combinação anterior**;
só Mickey muda: 57 pixels RGB, 34 acima de diferença 8, numa borda interna
preta/vermelha/branca. O recorte ampliado foi inspecionado: muda a curvatura
de um detalhe estreito. Não há referência vetorial para declarar ganho de
fidelidade ali. A vaca conserva exatamente o resultado das seams; os seus
sete pixels distintos do `contact-tip` puro já existiam antes desta rodada.

Verificações: **120 testes Python passando** (116 anteriores + quatro,
integrações WASM habilitadas, sem skips); **128 testes Rust + dois doctests**;
build WASM offline; **66/66 SVGs e RGBA anteriores exatos com novas flags
desligadas**; **36/36 SVGs de produção exatos à baseline**. `prepare.py
--neck-fit` reconstruiu a cadeia com `git apply --check`. Os 41 arquivos
Rust coincidem após normalizar EOL/espaços finais (35 byte-exatos; 38 apenas
com EOL normalizado). O build da árvore reconstruída também passou e
reproduziu SVG bruto, final e RGBA das quatro variantes locais exatamente.
Os hashes dos dois binários são distintos e estão registrados; não se afirma
identidade binária entre caminhos de compilação diferentes.

Relatórios autoritativos sob `outputs/backend-investigation/`:
`neck-fit-{trace,support,junction}`, `neck-{fit,junction}-{full,real}`,
`neck-fit-disabled`, `neck-fit-production`, `neck-fit-rebuilt-check` e
`neck-fit-final-review`. Este último agrega cadeia causal, controles,
regressões, zooms corretos com a translação da referência e medições 8×/16×.
`neck-fit-review` foi preliminar; `neck-fit-review-final` teve falha de
namespace na renderização. Não usar seus gráficos no lugar da revisão final.

**Conclusão:** causa geométrica identificada e alvo corrigido sem perder a
ponte nem sua topologia, mas ainda não há evidência de segurança geral.
`junction-back` é compensação local para um corte com suporte inadequado,
não eliminação da sensibilidade global da fase dos cortes. Não promover.
Próximo incremento: verificar estabilidade por sentido/início de percurso e
transformações da mesma junção, além de explicar a pequena regressão de
área em 384 px e aprovar o detalhe real alterado, antes de qualquer integração.
Testes sintéticos já cobrem translação, rotação e escala, não garantem
invariância à reversão do contorno. Sem commit/push; `src/` intacto.

## 2026-09-16 — Três perdas residuais após a correção experimental das seams

Checkpoint anterior ao diagnóstico geométrico de 17/09 acima; as seções
seguintes registram etapas anteriores da mesma investigação.

Escopo desta rodada: `arcs-192-phase0`, `thin-neck-192-phase0.5` e
`curved-stroke-384-phase0`. A correção `hole-run-relative` + `curve-anchor` das
seams permaneceu isolada e não foi modificada. Os registros
`residual-stage-audit`, `residual-split-ablation` e `residual-ownership-audit`
confrontam o mesmo raster de entrada com controle nativo e `contact-tip`.
Omitir uma divisão por vez foi **ablação diagnóstica**: IDs e coordenadas desses
registros nunca entram no algoritmo proposto.

| Caso | Primeira divergência causal | Propagação até o gate | Omissão dessa divisão |
| --- | --- | --- | --- |
| `arcs-192-phase0` | A região rejeitada de 17 px é dividida: 10 px para azul e 7 para branco, embora os 7 sejam antialias azul-escuro. | A máscara já perde esses pixels; contorno e Bézier ampliam a diferença. Máximo final 1,00→1,0308 px. | SVG bruto e RGBA voltam **byte a byte** ao controle; máximo 1,00 px. |
| `thin-neck-192-phase0.5` | De uma faixa rejeitada de 55 px, 53 ficam com branco e 2 pontas passam a dois componentes azuis. | A segmentação muda só 2 pixels. A ponte melhora (área descoberta na ROI: 21→0 px²), mas a curva do círculo direito passa a errar 0,7906 em vez de 0,75 px. Polígono e suavização já têm pico 0,7906 em ambos; somente o Bézier do controle o reduz a 0,75. | SVG/RGBA voltam exatamente ao controle, mas a ponte perde os 21 px²; veto completo não é solução. |
| `curved-stroke-384-phase0` | Região rejeitada de 20 px: 12 para branco, 8 para azul no arco. | Máscara e contornos mudam. O SVG **bruto** melhora a ROI da elipse (373,3125→373 px² descobertos), mas no SVG final o gate compara 368,125→368,1875 px². O pós-processador não muda nenhuma geometria/path: só 3/8 fills no controle e 4/9 no `contact-tip`; o render/classificador de antialias após essas trocas amplifica a diferença para o sinal contrário. | SVG bruto e RGBA voltam exatamente ao controle; ROI final volta a 368,125 px². |

Assim, os três compartilham **a primeira operação divergente** (partição/fusão
de uma região rejeitada), mas não a mesma falha estrutural final: borda
atribuída ao fundo em `arcs`, troca de curvatura induzida por duas pontas em
`thin-neck`, e interação entre geometria já diferente e recoloração/render na
curva de 384 px. Extração, polígono, suavização, Bézier e SVG foram medidos
separadamente; não há evidência de um `fill-rule` ou de uma seam comum aos três.

### Hipóteses testadas apenas na sonda

`visioncortex-0.8.10-residual-audit.patch` adiciona um observador de origem e
o modo **isolado** `local-guard-contact-tip-color`. A regra compara o pixel
original com as cores dos destinos *já presentes* na partição; só propõe
reassociação se a distância RGB quadrática atual superar em 2× a alternativa.
Continua exigindo cobertura e ligação de todos os pixels. O primeiro ensaio,
sem restringir o tipo de borda, resolveu `arcs` e a curva de 384 px, mas criou
uma ilhota coral de 1 pixel em cada uma das seams de 192 e 384 px. Gate: **3/54**
reprovados (`seam-192-phase0.5`, `seam-384-phase0.5` e `thin-neck`). Rejeitado.

A segunda hipótese só executa essa correção quando os dois destinos usados na
partição formam um par **neutro/colorido** (canais do neutro variam no máximo
8 unidades). O limiar 8 e a razão 2 são hipóteses, não parâmetros aprovados.
Isso impede o salto azul→coral nas seams e não usa cor/ID/coordenada de fixture
como condição. No alvo, o máximo de `arcs` caiu de 1,0308 para **0,9014 px**;
na elipse de 384 px a área descoberta final caiu de 368,1875 para
**355,3125 px²**. `thin-neck` ficou em 0,7906 px, ainda acima do controle
0,75. As três seams corrigidas continuam com coral residual zero, topologia
correta e máximo 0,7071 px.

Recalculando a topologia **a partir da máscara nova** (não da máscara antiga),
o gate estrito ficou em **1/54 reprovado**, apenas `thin-neck-192-phase0.5`.
Houve 14/54 máscaras alteradas e descritores segmentados de área diferentes
do `contact-tip`, mas **nenhuma** mudou contagem de componentes ou buracos;
nenhuma ficou com pixel raster descoberto. Isso não equivale a
aprovação. Contra o candidato anterior das seams, não apenas contra o controle
nativo, pioraram seis medições: `thin-neck-384-phase0.5` (+44,3125 px² de
diferença total e máximo 0,75→0,7906), quatro `inclined-neck` em diferença
total (+1,75 a +4,25 px²) e `curved-stroke-384-phase0.5` na cobertura da
elipse (300,6875→307,6875 px²). Esses casos ainda passam o gate relativo ao
controle, mas são regressões frente ao melhor experimento anterior.

Ablação independente da ponte de 192 px: devolver só a ponta direita ao
branco restaura máximo 0,75, porém perde 4,125 px² de cobertura na ponte;
devolver só a esquerda perde 4,3125 px² e ainda deixa máximo 0,7906.
As pontas são praticamente simétricas no raster. Não existe evidência para
escolher um lado por cor, tamanho ou posição; nenhuma regra assim foi
integrada. A causa geométrica da diferença de ajuste Bézier ainda requer
investigação própria.

Nas **12 imagens reais**, a variante restrita mudou quatro renders comparados
ao candidato anterior: cubo (4.064 pixels RGB), robô limpo e sua duplicata
`small-regions-clean` (610 cada), e vaca (712). Os demais 8 foram exatos.
Número de paths e cores permaneceu igual nesses quatro; comparação visual em
tamanho inteiro do cubo/robô não mostrou defeito grosseiro, mas sem referência
vetorial e inspeção ampliada isso **não prova ganho**. A mudança anterior das
seams era de só 7 pixels de antialias na vaca; portanto a regra cromática
expande bastante o raio de mudança nas imagens reais.

Verificações: 54 controlados com gate completo; 12 reais; 116/116 testes Python;
123 testes + 2 doctests Rust; build WASM offline; 66/66 SVGs brutos e RGBA
exatos ao `contact-tip` com as flags novas desligadas; **36/36 SVGs de produção
exatos** à baseline. Reconstrução offline do patch em
`residual-source-verify-fixed`: 52/52 arquivos equivalentes após normalizar
quebras de linha e newline final. O patch fica sobre a árvore ignorada de
`outputs/`, sem mexer em `src/`, `main.py` ou dependências. Os relatórios
principais estão em `residual-neutral-controlled-verified/report.json`,
`residual-neutral-real/report.json`, `residual-neck-ablation/report.json` e
`residual-production-verify/report.json` sob `outputs/backend-investigation`.

**Decisão:** nem a regra de cor nem a ablação de uma ponta estão prontas para
produção. Prosseguir no mecanismo do Bézier na junção círculo/ponte e ampliar
contraexemplos da regra neutro/colorido antes de qualquer promoção. Sem commit
nem push nesta rodada.

## Continuação em 16/09 — de máscara limpa a SVG com coral nas seams

Esta seção é posterior à seção “Junções por contato” registrada abaixo no
arquivo e parte dos resultados `junction-tip-*` já concluídos; não
repete a busca de parâmetro de cor nem altera o pipeline instalado. A sonda
`tools/seam_path_audit.py` usou o **mesmo RGBA segmentado** do `contact-tip` e
interrompeu a geometria nos estágios pixel, remoção de degraus, polígono,
suavização e spline Bézier. O SVG final sem flags foi confirmado byte a byte
igual ao `contact-tip` anterior nas seis seams. Uma verificação adicional com
as opções desligadas confrontou todos os **66 casos** (54 controlados + 12
reais): SVG bruto e RGBA idênticos em 66/66. Os SVGs de prefixo mostram as
três camadas na ordem coral (fundo), branco com recorte e azul.

| Seam fase 0,5, coral na ROI inferior (px²) | 96 | 192 | 384 |
| --- | ---: | ---: | ---: |
| Máscara segmentada / contorno pixel | 0 / 0 | 0 / 0 | 0 / 0 |
| Após `remove_staircase` | 5,125 | 10,25 | 20,5 |
| Após `limit_penalties` / suavização | 5,125 | 10,25 | 20,5 |
| Spline final | 5,0625 | 10,0625 | 20,125 |

Nas três seams fase zero todos os estágios têm coral zero nessa ROI. **Primeira
operação causal:** `PathSimplify::remove_staircase`, antes da simplificação por
penalidade e da curva. Na seam de 96px, por exemplo, o recorte branco desce
um pixel entre duas retas horizontais longas; o estágio pixel mantém as duas
quinas, mas `remove_staircase` liga seus extremos com uma diagonal. O contorno
azul é gerado separadamente e não cobre toda a área que essa diagonal expõe.
O coral já existente como camada de fundo reaparece por ordem/sobreposição,
não por nova classificação de cor ou perda de cobertura na máscara. O
`fill-rule` implícito (`nonzero`) não explica a diferença: pixel e polígono usam
o mesmo recorte/ordem, mudando apenas o contorno.

Há **um segundo mecanismo** no canto superior. Nos 96/192/384px fase 0,5 o
polígono e o path suavizado ainda rendem um componente coral; só a etapa de
ajuste Bézier cria uma ilhota separada (em 192px: dois pixels no render 4×,
posição diagnóstica x=84, y=83–84). O ponto `(-1,1)` relativo ao azul existe
no path suavizado, mas o ajuste de curva passa por ele sem transformá-lo em
âncora; o azul cobre menos a borda antialias do recorte branco. Os SVGs
`*-prefix-1/2/3.svg` e os RGBs por prefixo confirmam a exposição progressiva
do coral. Posição e IDs são apenas evidência, nunca condições da regra.

### Regras experimentais e gate integral

O patch isolado `visioncortex-0.8.10-seam-contours.patch` adiciona modos de
diagnóstico por ambiente. `hole-run-relative` preserva um degrau de 1px entre
retas paralelas de mesmo sentido **somente em recortes**, quando ambas as retas
têm pelo menos 1/4 da dimensão menor do contorno (mínimo 2px). A regra não
usa cor, ID nem coordenada de fixture. `curve-anchor` ancora quinas inteiras
com diagonal de 1px e mudança de direção mensurável no ajuste Bézier. São
duas intervenções separadas, e a fração 1/4 e o limiar de ângulo ainda são
hipóteses experimentais, não parâmetros aprovados.

| Variante sobre `contact-tip` | Falhas no gate de 54 | Resultado relevante |
| --- | ---: | --- |
| Preservar todas as quinas com um lado longo | 38 | Corrige coral, destrói detalhes/curvas; rejeitada. |
| Preservar degrau entre retas em recortes | 7 | Corrige faixa inferior, mas introduz falhas em arcos; rejeitada. |
| Mesmo degrau com comprimento proporcional | 6 | Sem novas falhas em relação a `contact-tip`; ilhota Bézier permanece. |
| Comprimento proporcional + âncora de curva | **3** | Três seams passam; ainda não passa gate total. |

O candidato combinado zerou a ROI inferior (5,0625/10,0625/20,125→0px²) e
restaurou 1 componente coral renderizado nas três seams, como a referência.
As máscaras segmentadas são idênticas ao `contact-tip` em **54/54** casos. O
SVG final mudou em apenas quatro: três seams e `curved-stroke-192-phase0`;
neste último, acrescentou um segmento e 0,0625px² de diferença total, sem
piorar cobertura local, topologia ou máximo de silhueta. Pontas, diagonais,
junções, coberturas e detalhes passaram nos critérios já existentes.

Restam **três reprovações**, com SVG do candidato byte a byte igual ao
`contact-tip` nesses próprios casos: `arcs-192-phase0` e
`thin-neck-192-phase0.5` (máximo da silhueta pior que controle), e
`curved-stroke-384-phase0` (cobertura local pior). São perdas da partição
anterior, não da reconstrução das seams. Não misturar esses mecanismos nem
relaxar o gate só porque 6→3.

Nas **12 imagens reais**, máscaras 12/12 idênticas; render 11/12 idêntico ao
`contact-tip`. Na vaca, sete pixels de antialias em uma linha (x=840–846,
y=691) mudaram de tom; não há ground truth vetorial para declarar ganho. A
variante menos restrita causou serrilhado visível no robô, motivo para
descartá-la. Os **36 SVGs de produção** foram refeitos e permaneceram
idênticos à baseline. Suíte Python: **116/116** com integrações Node/WASI;
visioncortex Rust: **123 unitários + 2 doctests**; build WASM offline passou.
Fonte reconstruída offline com o novo patch: **52/52 arquivos iguais** após
normalizar finais de linha. WASM auditado SHA256
`0e146eb503323e159d137d3192c52bcf258f9a2bb2be6bddd31c7e0817e3d54c`.

Relatórios em `outputs/backend-investigation/seam-path-{substage,guard1,
guard2,guard3,smooth-stage,curve-anchor}/report.json`,
`seam-contour-{guard1,hole-run,relative,combined}-controlled/report.json`,
`seam-contour-{hole-run,relative,combined}-real/report.json` e
`seam-production-verify/report.json` e
`seam-contour-disabled-verify/report.json`; a árvore reconstruída está em
`seam-source-verify`. O relatório `seam-path-stage-fixed` também preserva a
primeira comparação pixel/polígono/spline.

**Decisão:** a causa da franja das seams está localizada e a correção
combinada funciona nelas, mas o candidato geral ainda **não está pronto para
produção**. O próximo incremento deve tratar separadamente as três perdas
remanescentes de partição e ampliar contraexemplos de contornos compartilhados
antes de propor promoção. Nenhum arquivo em `src/`, `main.py` ou dependências
foi modificado; sem commit ou push.

## 2026-09-16 — Junções por contato e perda de uma ponta curva

Atualização mais recente colocada antes do detalhamento histórico de 10/09,
para facilitar a retomada; a seção antiga abaixo permanece como checkpoint.

### Ablação da junção que estava pendente

A execução interrompida em 14/09 já havia gerado `junction-ablation`,
`junction-contact-ablation`, `junction-{geometry,counterexamples,stress,regressions}`
e o patch experimental `visioncortex-0.8.10-junction.patch`. A auditoria final
foi completada em `junction-final-audit-20260914.json`: 54 controles nativos,
comparadores anteriores exatos, cobertura completa e 36 SVGs de produção
idênticos. Os 100 testes então existentes passaram com as integrações WASI.

Na junção de 192px/fase 0,5, os merges 500→739, 272→501 e o estado posterior
739→501 não são efeitos independentes: retirar um veto pode fazer outro deixar
de ocorrer. As combinações solicitadas em `junction-ablation` devem ser lidas
pelas intervenções **efetivamente registradas**, não apenas pelo nome da linha.
O pin diagnóstico em 501 muda uma atribuição, mas também dispensa o veto axial
integral dessa origem; sozinho não prova que o pixel explica toda a diagonal.

O candidato `anchor` fixa somente contatos diretamente expostos; `contact-run`
fixa cada componente 4-conectada da máscara de testemunhas axiais ao seu único
destino exposto. Um componente pode conter pontos sem contato direto: na junção
501, um ponto expõe 424 e o segundo é propagado. Com `contact-run`, a área
descoberta da ROI diagonal voltou a 0,125px² nos tamanhos 96/192/384 (igual ao
controle), enquanto `union` perde 17/33,75/67,25px². `anchor` não recuperou a
diagonal. A cobertura raster e a ligação de cada divisão ao destino foram
preservadas. Nenhum ID de fixture é condição desses candidatos.

### A nova perda foi isolada

`contact-run` introduziu perda no traço curvo de 192px/fase 0,5: elipse
descoberta 68,25→85,1875px²; curva aberta 23→23,25px²; máximo da silhueta
1,457738→1,5px. O XOR global até melhora (582,25→526,625px²), provando que
essa medida sozinha não protege detalhes. `anchor` é pior nesse caso:
94,6875px² descobertos na elipse e máximo 21,478188px.

A máscara de `contact-run` protegeu 37 dos 54 pixels da origem diagnóstica 262;
só um deles tinha o destino 323 diretamente exposto. A divisão resultante
mandou 53 pixels a 323 e o pixel 5883 ao fundo 2. Esse pixel toca o apoio fino
552, excluído da lista de destinos sólidos. O veto integral da origem 262 devolve
SVG e RGBA exatamente a `union`; vetar apenas a operação posterior 552 deixa o
resultado de `contact-run`. Assim, a primeira decisão causal está em 262. O
tamanho da máscara, por si só, **não** foi provado como causa: proteger só uma
âncora produz perda ainda maior.

Para separar o destino do pixel da cascata, o patch diagnóstico
`visioncortex-0.8.10-contact-loss.patch` permite reatribuir **um** pixel depois
da proteção, somente com contexto explícito. A verificação de cobertura e
ligação continua ativa. Em 5883: manter fundo 2 não muda nada; enviar a 552
recupera cobertura local, mas mantém máximo 1,5px e piora o XOR global para
586,75px²; enviar ao componente protegido 323 recupera os 68,25/23px² locais
e o máximo 1,457738px. Na junção 501, devolver o segundo ponto de contato ao
fundo reproduz a perda da diagonal. Isso confirma a importância da **ligação
na ponta** em ambos os casos, sem estabelecer ainda uma regra universal.

### Variante espacial mínima e gate completo

`visioncortex-0.8.10-contact-tip.patch` acrescenta `local-guard-contact-tip`
apenas à sonda. Parte de `contact-run` e reassocia ao único destino protegido
adjacente uma parte residual com **exatamente um pixel**. Não usa IDs fixos,
tolerância de cor, raio novo ou ajuste de spline. Nos 54 casos controlados a regra
atuou uma única vez, em 5883→323; nas 12 imagens reais, seus SVGs experimentais
ficaram byte a byte iguais aos de `contact-run`. A condição é uma hipótese
geométrica estreita, não uma decisão aprovada para produção.

| Modo | Reprovações no mesmo gate de 54 casos | Junção tripla fase 0,5 | Curva 192/fase 0,5 |
| --- | ---: | --- | --- |
| `union` | 9 | diagonal perdida | preservada |
| `anchor` | 12 | diagonal perdida | piora acentuada |
| `contact-run` | 7 | diagonal recuperada | nova perda |
| `contact-tip` | 6 | diagonal recuperada | cobertura e máximo recuperados |

As **seis reprovações restantes** de `contact-tip` são `arcs-192-phase0`
(silhueta), as três seams fase 0,5 (topologia renderizada e coral residual no
SVG), `thin-neck-192-phase0.5` (silhueta) e `curved-stroke-384-phase0`
(cobertura local). Na seam fase 0,5 ainda há 5,0625/10,0625/20,125px² de
coral externo no SVG, embora a segmentação esteja limpa. Não relaxar esse gate
nem chamar a variante de solução final.

Relatórios: `junction-loss-final/report.json` documenta ablações por operação e
por pixel; `junction-tip-{geometry,counterexamples,stress,regressions}/report.json`
contém a bateria completa; `junction-tip-final-audit-20260916.json` confirma
comparadores anteriores, cobertura, vaca e produção. O fonte foi reconstruído
offline em `junction-tip-source-check`: 52/52 arquivos iguais aos compilados
após normalizar LF/CRLF. Binário WASI SHA256
`e1dabfb23c2dacc7c9dee7d46fa0508e9f774cb4e246efa7df7a048dcefd958f`.
Os 36 SVGs de produção permanecem idênticos. Os testes finais devem ser lidos
junto do gate vermelho: **116 testes passaram**, com todas as integrações
Rust/Node habilitadas. Testes verdes não aprovam o backend.

Próximo incremento: investigar a franja **no SVG** e a topologia das seams já
segmentadas sem coral, delimitando contorno compartilhado/âncoras após provar
que a partição não piora pontas e curvas. `arcs`, `thin-neck` e o contorno de
384px continuam controles obrigatórios. Não integrar os patches no pipeline.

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

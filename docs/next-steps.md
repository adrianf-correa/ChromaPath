# Próximas etapas do ChromaPath

Este é o ponto de retomada atualizado em 16 de setembro de 2026.

## Incrementos concluídos

Foi criado um comparador automático para avaliar uma imagem com os dois fluxos:

1. gerar um SVG diretamente com o VTracer;
2. gerar outro SVG com o pipeline completo do ChromaPath;
3. preservar também a etapa preparada, antes da simplificação final das cores;
4. contar caminhos, cores de preenchimento e tamanho dos três arquivos;
5. salvar os resultados lado a lado em `outputs/`;
6. apresentar um relatório curto no terminal.

Essa ferramenta é destinada ao desenvolvimento. O fluxo principal continua
simples, recebendo somente a imagem e produzindo o SVG final.

O comparador também foi executado sobre os quatro casos locais. A linha de base
com caminhos, cores e tamanho foi registrada em `docs/experiments.md`.

A primeira tolerância adaptativa também foi implementada. Ela escolheu Delta E
1 para o cubo, 7 para Perflex e Mickey e 8 para a vaca, produzindo arquivos
idênticos aos quatro resultados anteriormente aprovados.

A primeira limpeza adaptativa de pequenas regiões também foi concluída. Em um
par controlado de mascotes limpo e ruidoso, ambos terminaram com 17 caminhos e
cinco cores. A regra só atua quando encontra um fundo uniforme e evidência
suficiente de resíduos, preservando a versão limpa sem alterações.

A proteção de detalhes separados também ganhou um caso reproduzível. Três
losangos pequenos e alinhados foram mantidos enquanto 14 resíduos aleatórios
foram descartados; os SVGs limpo e ruidoso ficaram idênticos.

Um terceiro caso protege uma única estrela irregular pela relação de forma,
posição e cor com o objeto principal. As versões limpa e ruidosa também ficaram
idênticas byte por byte.

## Próximo incremento

A primeira rodada de geometria foi concluída sem alterar o comportamento do
produto. O [ensaio](geometry.md) tem 24 entradas controladas e seis ajustes.
Comprimento 10 reduz 25,8% dos segmentos no total, mas piora alguns detalhes
locais; união de curvas a 60 cria uma franja adicional e foi rejeitada como
padrão geral. Não implementar uma regra por resolução ou número de cores com
base apenas nesses resultados. Os 37 testes passaram e os 36 SVGs da comparação
anterior ficaram byte a byte iguais. Detalhes em [experimentos](experiments.md).

O diagnóstico da franja subpixel também foi concluído. Nas seis entradas de
`seam`, o raster preparado é idêntico à entrada e o SVG preparado é idêntico
ao final. O coral indevido nasce no tracing e depende da filtragem do backend:
`filter_speckle` 1, 2 e 4 preservam o problema; 0 remove o coral, mas multiplica
caminhos/cores e mantém outros resíduos. Mudar precisão, diferença de camadas
ou hierarquia não resolveu. Normalizar misturas na borda externa também foi
testado e rejeitado por piorar silhuetas e diagonais. Não repetir essas trocas
como se fossem correções ainda não testadas.

**Investigação interna concluída em 08/09: causa confirmada, categoria B.**

O pacote Python 0.6.15 usa núcleo Rust 0.6.12 e visioncortex 0.8.10. Em
`runner.rs::patch_good`, filtro positivo também rejeita faixas finas cujo
perímetro é igual à área, mesmo que tenham centenas de pixels. Em
`BuilderImpl::stage_2`, a escolha global por cor e `merge_cluster_into` fundem
a faixa inteira ao vizinho. A cadeia observada foi 304→608 pixels→coral.
A franja já existe no mapa segmentado, antes das curvas.

Dois patches isolados foram testados nas 24 geometrias e rejeitados: preferir
vizinho sólido mantém a franja; preferir maior contato reduz o defeito, mas piora
pontas/diagonais (até 6 px de erro máximo). Não promover nenhum deles ao produto.

A alpha 1.0.0a3 também foi avaliada separadamente: o frontend clássico mantém
a franja; watershed zera o coral externo, mas muda outras geometrias e transforma
o fundo transparente do cubo em preto opaco. **Não migrar automaticamente.**
Zerar o coral não eliminou todas as faixas intermediárias da borda.

**Divisão espacial testada em 08/09: melhora parcial, ainda rejeitada.**

A sonda agora consegue repartir uma folha rejeitada entre destinos locais,
com cobertura completa e verificação de caminhos de quatro vizinhos até o destino.
Foram comparados geodésico, contato 3×3 e geodésico restrito a regiões maiores
que `filter_speckle²` (`local-long`). A última opção foi a mais conservadora:
mantém exatamente os 12 casos de pontas/diagonais e zera o coral indevido no
mapa segmentado das seis seams. Não está pronta para produção.

Dois bloqueios foram confirmados:

- `thin-neck-96-phase0`: todos os candidatos apagam uma ponte legítima, passando
  de uma região azul conectada para duas. A vaca também perde a continuidade de
  contornos finos. **Cada trecho ligado ao destino não garante conectividade
  do desenho.** A proteção por área, sozinha, não distingue faixa de linha.
- Mesmo com a segmentação sem coral externo, o spline conservador reintroduz
  5,0625 / 10,0625 / 20,125 px² nas fases 0,5. A ablação com contornos pixel,
  mantendo as máscaras RGBA idênticas, dá zero. Não adotar modo pixel como solução.

**Proteção de traços testada em 09/09: pontes e barreiras fechadas recuperadas,
mas contornos abertos continuam sendo perdidos. Não aprovada.**

Foram comparados quatro vetos que cancelam a divisão inteira e retomam o merge
original: mesmo ID em lados opostos com alcance 1; alcance 2; alcance 2 incluindo
diagonais; e alcance 2 axial aceitando também IDs distintos de cor exatamente
igual (`local-guard-barrier`). Não houve retuning de cores ou curvas.

O último foi o melhor compromisso: preserva a ponte `thin-neck-96-phase0` e os
dois `curved-stroke-192` byte a byte como o controle, recupera as orelhas da vaca
e mantém coral zero na segmentação das seis seams. Os 12 casos de pontas/diagonais
permanecem exatos. Mas perde trechos abertos das laterais da vaca e ainda reprova
10 dos 54 casos controlados. Incluem linhas, junções e um contorno de 384px;
os três resíduos pós-spline e uma piora da silhueta de arcs também permanecem.
O veto diagonal tem menos reprovações por contagem, porém devolve quase toda a
franja (80,75/162/324 px² no SVG), portanto não é uma alternativa melhor.

**Continuidade aberta investigada em 09–10/09: ganhos locais confirmados,
com nova piora da silhueta; ainda não aprovada.**

A vaca perdia trechos porque seus apoios finos eram excluídos da lista de
destinos sólidos. Nas linhas, quatro pixels transferidos antes ao fundo
alteravam sua média inteira e invertiam a decisão sobre bordas de centenas de
pixels. Uma ablação somente dessa transferência confirmou a causalidade.
Não é o Delta E do pós-processamento, e não deve ser corrigido por ele.

Foram comparados `chain`, `ring`, `open`, `ribbon2` e `ribbon`. `ring` protege
barreiras fechadas; `ribbon` acrescenta um veto para origens alongadas (4:1 por
segundos momentos) cujo destino original tem poucos pixels interiores.
Recupera as duas laterais medidas da vaca (535 pixels cinza antes perdidos,
agora zero) e deixa o SVG de thin-lines-384-phase0.5 idêntico ao controle.
Mas o erro máximo da silhueta das seams sobe de 0,7071 para 1,25/1,75/3 px.
Coral segmentado continua zero, e no SVG resta 5,375/10,3125/20,625 px².
O gate passou de 10 para 6 reprovações, sem aprovação. Não selecionar pelo total.

**Ablação e geometria do apoio concluídas em 10/09; documentação de retomada
finalizada em 14/09. Dois candidatos novos, ambos ainda reprovados.**

As oito combinações dos vetos 196→499, 273→502 e 1024→502 foram testadas.
Retirar somente 196 zera o coral, mas piora o erro máximo para 3 px; retirar os
três reproduz `barrier`, com máximo 0,7071 px e coral 10,0625 px². Há efeitos
entre decisões: não escolher um veto isolado apenas porque ele zera a franja.

`support` exige alongamento 4:1 do destino; `union`, da união origem/destino.
Ambos corrigem a deformação das seis seams, mantêm linhas, laterais da vaca,
ponte de 96px e contornos de 192px. Os 12 SVGs brutos anteriores ficam idênticos
a `ribbon`, incluindo os 535 pixels cinza recuperados nas ROIs da vaca.
Mas as três fixtures de junção em fase 0,5 perdem parte da diagonal e pioram
componentes no render. Ambos reprovam **9/54**, contra 6/54 de `ribbon`.
Ainda restam 5,0625/10,0625/20,125 px² de coral no SVG das seams fase 0,5.
PCA global do apoio ou da união não comprova continuidade no contato.

**Próximo trabalho exato: decompor a regressão das junções antes de testar
proteção local por trecho, em vez de outro veto global da origem inteira.**

1. Ler `experiments.md`, seção “Ablação dos vetos e geometria do apoio”, e
   `tools/backend_probe/README.md`, seção de continuidade. Relatórios finais:
   `continuity-{geometry,counterexamples,stress,regressions}`, `continuity-context`,
   `continuity-ablation-final` e `continuity-final-audit.json`, todos em
   `outputs/backend-investigation`. Não repetir a ablação da seam como hipótese nova.
2. Usar a sonda `target-continuity-candidates/wasm32-wasip1/release/chromapath-backend-probe.wasm`.
   O quinto patch é `visioncortex-0.8.10-continuity.patch`, depois dos quatro
   anteriores. A reconstrução offline está em `continuity-source-check`.
   Manter `barrier`, `ribbon`, `support` e `union` como comparadores, não produção.
3. Instrumentar/ablar a cadeia de triple-junction-192-phase0.5: 500→739
   (continuação vertical preservada), 272→501 (topo perpendicular), e o estado
   posterior 739→501. O contexto já registra geometrias diferentes em `support`
   e `union`, mas não prova qual transferência causa cada perda na diagonal.
   A ROI central `junction` não perde cobertura; medir a ROI `diagonal` e
   componentes, sem confundi-las. IDs continuam exclusivos do diagnóstico.
4. Só então formular um critério mínimo para o **trecho de contato**: comparar
   proteção parcial com veto integral, permitindo repartir o restante da faixa.
   Manter cobertura e ligação de quatro vizinhos, e verificar conectividade do
   desenho separadamente. Não reduzir o fator 4, acrescentar tolerância de cor,
   aumentar raio global ou preservar indiscriminadamente apoios em L/U.
5. Exigir vaca, linhas, ponte de 96px, contornos de 192px, seam positiva e os
   54 casos + 12 imagens anteriores. Os 36 SVGs de produção devem seguir exatos.
   `support`/`union` falham em arcs-192-phase0; três seams fase 0,5;
   thin-neck-192-phase0.5; três triple-junction fase 0,5; curved-stroke-384-phase0.
   Não relaxar o gate nem escolher pela contagem total de reprovações.
6. Não abrir ajuste de spline enquanto essa partição causa regressão de
   detalhes/cobertura/silhueta. Depois, se passar, limitar a investigação a
   contornos compartilhados/âncoras. Não usar preenchimento compensatório,
   Delta E, modo pixel como solução, watershed ou troca de backend.
7. Não integrar sem passar na franja **do SVG**, topologia, cobertura local,
   silhueta, limpeza e detalhes. Se exigir reescrita ampla, delimitar outro
   incremento antes de fazê-la. Sem commit ou push automático.

A suíte atual tem **86 testes aprovados com Rust/Node habilitados** (21 testes
opcionais de integração; sem as ferramentas, 65 passam e 21 são ignorados).
Os **36 SVGs de produção seguem byte a byte iguais**. Suíte verde valida as
ferramentas e controles; o gate de aceitação do candidato continua vermelho.
Nenhum arquivo de produção foi alterado. Os patches e ferramentas experimentais
não devem ser conectados ao produto. Não houve commit ou push automático.

### Atualização da investigação — 16/09

O plano acima descreve o checkpoint de 14/09. A ablação das junções e as duas
proteções parciais (`anchor` e `contact-run`) foram concluídas em experimento.
`contact-run` recuperou as três diagonais de junção, mas perdeu cobertura local
e piorou a silhueta em `curved-stroke-192-phase0.5`; `anchor` foi pior.
Ainda não existe candidato aprovado para produção.

A perda nova foi isolada na origem diagnóstica 262. Vetar **essa** divisão
restaura exatamente o SVG/RGBA de `union`; vetar a operação posterior 552 não
muda o resultado. Na primeira partição, o pixel de ponta 5883 vai ao fundo 2.
Reatribuir só esse pixel ao destino protegido 323 recupera a cobertura local e
o máximo da silhueta; reatribuir ao apoio fino 552 recupera a cobertura local,
mas não o máximo. Na junção 501, a proteção do segundo pixel de contato é
necessária para manter a diagonal. IDs são apenas diagnósticos da fixture.

A regra experimental `contact-tip` reassocia uma parte residual de **um único
pixel** ao único trecho protegido adjacente. Nos 54 casos ela atuou uma vez,
recuperou a curva de 192px e manteve as três junções. Nos 12 casos reais ficou
idêntica a `contact-run`; os 36 SVGs de produção continuam byte a byte iguais.
Fonte Rust reconstruído offline (52/52 arquivos iguais), cobertura e ligação
confirmadas. Relatórios e auditoria estão em `junction-loss-final`,
`junction-tip-{geometry,counterexamples,stress,regressions}` e
`junction-tip-final-audit-20260916.json`, sob `outputs/backend-investigation`.
Detalhes e números em [experiments.md](experiments.md), seção de 16/09.
**116 testes passaram com todas as integrações WASI habilitadas.**

**Gate continua vermelho: 6/54.** Falham `arcs-192-phase0`, as três seams
fase 0,5 por coral residual **no SVG** e topologia renderizada,
`thin-neck-192-phase0.5` e `curved-stroke-384-phase0`. Os testes verdes e a
melhoria de 7→6 reprovações não autorizam integrar o patch.

**Próximo trabalho delimitado:** estudar apenas por que a segmentação sem
coral das seams ainda produz 5,0625/10,0625/20,125px² de coral no SVG, sem
abrir ajustes globais do spline. Usar contornos compartilhados e âncoras
mensuráveis como hipóteses locais; antes de qualquer candidato, verificar se
melhora as três seams sem degradar arcs, thin-neck, curved-stroke-384, pontas,
diagonais, vaca, os 54 controlados e os 12 reais. Manter `contact-tip` apenas
como comparador experimental; nada em `src/`, `main.py` ou dependências muda.
Sem commit/push automático.

### Checkpoint posterior — contorno e SVG das seams (16/09)

A investigação delimitada acima foi **concluída em experimento**. A máscara
segmentada segue limpa; o coral inferior nasce primeiro em
`PathSimplify::remove_staircase`, que transforma em diagonal um degrau de 1px
entre duas retas longas do recorte branco. A curva Bézier cria separadamente
uma ilhota superior porque deixa de ancorar uma quina curta ainda presente no
path suavizado. O coral é a camada de fundo exposta pela sobreposição de
contornos gerados independentemente; não voltou à segmentação. A ordem das
três camadas foi confirmada e `limit_penalties`, suavização e `fill-rule` não
são a primeira causa da faixa inferior.

O patch **somente experimental** `visioncortex-0.8.10-seam-contours.patch`
preserva apenas degraus entre trechos paralelos relativamente longos de
recortes e acrescenta âncoras geométricas curtas no ajuste Bézier. A
combinação zera a franja das três seams, corrige sua topologia renderizada e
não altera a segmentação. Gate completo: **3 reprovações em 54**, contra 6
do `contact-tip` e 7 do `contact-run`. Os três casos restantes são
`arcs-192-phase0`, `thin-neck-192-phase0.5` e `curved-stroke-384-phase0`;
os SVGs nesses casos são idênticos aos de `contact-tip`, logo **não são o
mesmo mecanismo das seams**. Uma regra menos restrita foi rejeitada após
degradar detalhes e o robô real. Na forma combinada, 11/12 renders reais
ficaram idênticos; na vaca, só 7 pixels de antialias mudaram de tom. Os 36
SVGs de produção seguem byte a byte iguais à baseline; 116 testes Python,
123 unitários Rust e 2 doctests passaram, e a fonte reconstruída coincidiu
em 52/52 arquivos. Resultados e limites estão em [experiments.md](experiments.md),
seção “Continuação em 16/09 — de máscara limpa a SVG com coral nas seams”, e
nos relatórios `seam-*` sob `outputs/backend-investigation`.
Com as flags diagnósticas desligadas, SVG bruto e máscara reproduziram
exatamente o `contact-tip` anterior nos 66 casos observados.

**Checkpoint posterior — três perdas residuais (16/09):** a ablação causal
localizou a primeira divergência de cada caso em uma divisão de região
rejeitada, mas as consequências não são iguais. Em `arcs`, 7/17 pixels azuis
antialias passam ao branco; em `thin-neck`, duas pontas escurecidas melhoram a
ponte mas mudam o ajuste Bézier do círculo direito; na curva de 384 px, 8/20
pixels passam ao azul, e a pequena reprovação final surge na interação dessa
geometria com os fills simplificados e o render — a simplificação não altera
paths. Vetar a divisão inteira restaura os SVGs de controle byte a byte nos
três casos, porém destrói o ganho de cobertura do `thin-neck`.

Uma hipótese de reassociação pela cor original do pixel, **somente entre um
destino neutro e um colorido**, corrigiu `arcs` e a cobertura da curva de
384 px e manteve as três seams corrigidas. A versão irrestrita foi rejeitada
por criar ilhas coral nas seams. Gate da versão restrita: **1/54 reprovado**,
`thin-neck-192-phase0.5`. Mesmo assim, ela piorou seis medições perante o
candidato anterior, alterou 4/12 renders reais (cubo, robô limpo/sua cópia e
vaca), e os limiares cromáticos ainda são hipótese. O reparo de uma ponta só
do `thin-neck` restaura o máximo da silhueta, mas perde 4,125 px² da ponte;
não é regra geral. Portanto **nenhuma dessas regras está pronta para
produção**. Os 116 testes Python, 123 testes + 2 doctests Rust, build WASM,
66 saídas anteriores com flags desligadas e 36 SVGs de produção exatos à
baseline passaram. Veja a seção “Três perdas residuais” de
[experiments.md](experiments.md) e os relatórios `residual-*`.

**Checkpoint mais recente — investigação exclusiva do thin-neck (17/09):**
a cadeia causal está fechada. A ponta muda a fase dos cortes acumulados ao
redor do círculo. Na parte inferior, uma amostra de subdivisão vira âncora
de uma cúbica com somente três amostras; a tangente muda, os controles se
cruzam e `retract_handles` recolhe ambos ao mesmo ponto. Os pontos inferiores
da máscara/polígono não mudaram. Não é simplesmente mistura de cores nem
uma cúbica atravessando indevidamente a quina da ponte.

O patch **isolado** `visioncortex-0.8.10-neck-fit.patch` adiciona trace do fit
e três ablações. `support-join` perde área na junção e foi rejeitada;
`support-back` melhora o alvo mas atua em quinas demais. A candidata
`junction-back` desloca apenas o corte de subdivisão problemático para um
vértice original anterior, quando termina numa aresta entre duas quinas
côncavas preservadas. Não altera partição, máscara, pontos suavizados,
cores, proteção das seams ou produção. Nenhum ID/coordenada do caso entra
na regra. Ativação: `prepare.py --neck-fit`, `probe(...,
fit_variant="junction-back")`; build registrada em `target-neck-fit`.

No alvo: ponte sem área faltante; máximo do círculo `0.790569 → 0.707107 px`
em 4×; máximo global `0.75 px`; um componente azul, nenhum furo. A melhora
permanece em 8×/16×. Gate ampliado com `contact-tip` + proteções das seams,
**sem ativar a regra cromática anterior**: 52/54 aprovados; apenas as duas
falhas antigas fora do alvo permanecem. Em relação a essa combinação,
52/54 SVGs e 11/12 renders reais são exatos. Limites que impedem promoção:
`thin-neck-384-phase0.5` aumenta divergência total em `1.1875 px²` apesar de
preservar máximo/cobertura/topologia; Mickey muda 57 pixels (34 com diferença
RGB >8) numa curva interna estreita, sem referência vetorial para provar ganho.
Não confundir este 2/54 com o 1/54 do modo cromático anterior: os modos não
foram combinados nesta rodada.

Validação: 120 testes Python (116 anteriores +4), 128 testes Rust +2
doctests, build e fonte reconstruída verificados; 66 SVG/RGBA anteriores
exatos com flags desligadas; 36 SVGs de produção idênticos. Evidência e
coordenadas diagnósticas: seção de 17/09 em `experiments.md` e relatórios
`neck-fit-final-review`, `neck-fit-junction`, `neck-junction-full`,
`neck-junction-real`, `neck-fit-rebuilt-check` sob `outputs/backend-investigation`.

**Próximo incremento técnico, sem refazer a causa já demonstrada:** testar
estabilidade da decisão por início/sentido do percurso e transformações da
mesma junção. Os testes sintéticos cobrem translação/rotação/escala, mas não
garantem reversão do contorno. Antes de promover, esclarecer a pequena
regressão de 384 px e validar visualmente o detalhe real alterado. A candidata
é uma correção local de suporte do fit, não solução geral da fase dos cortes.
Não afrouxar o gate nem integrar por causa de contagem agregada. Se houver
mudança na regra, repetir primeiro o gate local e só depois a auditoria ampla.
Correções das seams e hipótese cromática continuam isoladas; expansão dos
casos cromáticos fica para outra rodada. Sem commit nem push.

Os comprimentos 6–10 ficam para uma rodada posterior com mais curvas pequenas
e casos reais. A referência de cor Delta E 8, quinas 45 e VTracer 0.6.15 continuam
mantidos. Uma futura avaliação da versão nova deve partir dos bloqueios já
medidos, sem repetir a consulta de existência da versão como se fosse novidade.

## Por que o comparador veio primeiro

O comparador cria uma referência repetível para avaliar mudanças futuras. Com
ele, poderemos melhorar uma imagem e verificar se vaca, Logo Perflex, cubo mágico
e Mickey sofreram regressões, sem depender somente da memória visual.

## Sequência depois do comparador

1. Reunir imagens próprias ou com licença livre para testes públicos.
2. Refinar a tolerância adaptativa de agrupamento das cores.
3. Detectar pequenas regiões e distinguir ruído de detalhes relevantes.
4. Avaliar o VTracer 1.0 em ambiente separado, sem substituir de imediato a
   versão `0.6.15` que já funciona.
5. Melhorar a geometria final: quinas, curvas, número de nós e frestas.
6. Consolidar o motor Python para execução no servidor e tratamento de erros;
   um comando de desenvolvimento `chromapath` é opcional, não requisito da 1.0.
7. Criar uma interface web simples, inicialmente com o motor Python existente.
8. Publicar a aplicação web; não criar instalador desktop.

## Direção da versão 1.0

A versão 1.0 será voltada a logos, ícones, mascotes e ilustrações vetorizáveis,
sem a promessa de tratar fotografias perfeitamente. A interface principal será
web, com envio da imagem, comparação visual e download do SVG. Decisão explícita
do usuário: somente web, sem versão `.exe`. Instalação e dependências serão
assuntos do servidor/ambiente de desenvolvimento, não do usuário do site.

## Decisões mantidas

- O programa não exigirá um número fixo de cores no fluxo principal.
- As escolhas técnicas deverão ser automáticas e baseadas na própria imagem.
- Machine learning só será considerado se as heurísticas tradicionais se
  mostrarem insuficientes.
- Gradientes e efeitos metálicos podem ser simplificados; eles não são a
  prioridade do MVP.
- O VTracer continuará como backend enquanto atender à qualidade necessária.
- Monetização e anúncios só serão avaliados depois de qualidade, experiência de
  uso e público real.

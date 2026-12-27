# Inventário do projeto

## Identidade e navegação em 27/12/2026

Comparação com os locks locais anteriores à revisão 0005. O lock npm passou de 394 para 435 entradas incluindo a raiz. No uv, o total de nomes distintos passou de 112 para 117. Nenhuma versão de pacote já presente foi alterada ou removida neste recorte.

| Adição direta | Responsabilidade |
| --- | --- |
| email-validator 2.4.0 | Validação sintática e domínio ASCII. DNS desabilitado. |
| tzdata 2026.6 | Dados de fuso para ZoneInfo, antes transitivos. |
| Authlib 1.10.0 e joserfc 1.8.0 | Cliente OAuth, PKCE e validação OIDC. |
| react-router 7.18.8 | Navegação e bloqueio de saída durante o envio. |
| @radix-ui/react-dropdown-menu 2.3.2 e @radix-ui/react-tooltip 1.5.2 | Menus, foco, teclado e dicas integrados aos tokens Tailwind. |

Python acrescentou ainda cryptography 51.0.1 e dnspython 2.9.2. O piloto opcional do Compose usa axllent/mailpit:v1.35.1. Os locks e os requirements com hashes são as fontes de instalação.

<details><summary>Novas dependências indiretas da interface</summary>

`@floating-ui/core@1.8.1`, `@floating-ui/dom@1.8.1`, `@floating-ui/react-dom@2.1.10`, `@floating-ui/utils@0.2.13`, `@radix-ui/react-arrow@1.1.22`, `@radix-ui/react-collection@1.2.5`, `@radix-ui/react-compose-refs@1.1.7`, `@radix-ui/react-context@1.3.2`, `@radix-ui/react-direction@1.2.2`, `@radix-ui/react-dismissable-layer@1.3.0`, `@radix-ui/react-focus-guards@1.2.3`, `@radix-ui/react-focus-scope@1.4.0`, `@radix-ui/react-id@1.1.8`, `@radix-ui/react-menu@2.3.2`, `@radix-ui/react-popper@1.5.2`, `@radix-ui/react-portal@1.3.2`, `@radix-ui/react-presence@1.1.16`, `@radix-ui/react-primitive@2.2.5`, `@radix-ui/react-roving-focus@1.3.0`, `@radix-ui/react-slot@1.5.5`, `@radix-ui/react-use-callback-ref@1.1.8`, `@radix-ui/react-use-controllable-state@1.3.5`, `@radix-ui/react-use-effect-event@0.0.8`, `@radix-ui/react-use-is-hydrated@0.1.5`, `@radix-ui/react-use-layout-effect@1.1.7`, `@radix-ui/react-use-size@1.1.9`, `@radix-ui/react-visually-hidden@1.2.18`, `@radix-ui/utils@0.0.7`, `cookie@1.1.1`, `detect-node-es@1.1.0`, `get-nonce@1.0.1`, `react-remove-scroll@2.7.2`, `react-remove-scroll-bar@2.3.9`, `react-style-singleton@2.2.3`, `set-cookie-parser@2.7.3`, `tslib@2.9.1`, `use-callback-ref@1.3.3`, `use-sidecar@1.1.3`.

</details>

As verificações `npm audit` e `pip-audit --local` não reportaram vulnerabilidades conhecidas nos ambientes consultados. Elas não certificam serviços externos ou o sistema operacional das imagens. Veja [o escopo de aceite](IDENTIDADE.md).

## Histórico de 26/12/2026

## Atualização de continuidade

A comparação dos locks da versão local 0002 com 0004 encontrou 380 e 394 entradas, incluindo a raiz. As duas adições diretas foram `pdfjs-dist@6.5.438` para PDF em canvas com worker local e `fflate@0.8.4` para ler partes selecionadas de OOXML. As outras 12 entradas são `@napi-rs/canvas@1.2.1` e variantes de plataforma. Nenhuma versão já presente mudou nessa etapa. O build de produção usa carregamento sob demanda. A distribuição do runtime Python continua sem instalador de pacotes. Consulte a [auditoria de imagens](CONTINUIDADE.md#imagens-e-dependências) separadamente do resultado de npm audit e pip-audit.

## Inventário histórico da primeira modernização

Comparação da árvore de trabalho antes da intervenção com os locks resultantes. Os manifests originais incluíam alterações locais fora do índice Git. A resolução inclui dependências opcionais, de desenvolvimento e de plataformas diferentes. Os locks registram hashes e as dependências entre pacotes. Os nomes Python seguem a normalização do registro. Um traço indica ausência do pacote naquela árvore.

## Segurança das dependências

O npm audit encontrou 27 entradas na árvore inicial, incluindo duas críticas. O pip-audit encontrou 62 avisos distribuídos em 12 pacotes fixados no requirements original. As unidades são diferentes e incluem dependências transitivas. As auditorias posteriores de npm, Python padrão e ambiente semântico Windows não encontraram avisos conhecidos. Isto não cobre imagens de contêiner ou falhas da aplicação.

### npm inicial

| Pacote | Severidade | Avisos ou origem |
| --- | --- | --- |
| @eslint/config-array | moderate | minimatch |
| @typescript-eslint/eslint-plugin | moderate | @typescript-eslint/type-utils, @typescript-eslint/utils |
| @typescript-eslint/parser | moderate | @typescript-eslint/typescript-estree |
| @typescript-eslint/type-utils | moderate | @typescript-eslint/typescript-estree, @typescript-eslint/utils |
| @typescript-eslint/typescript-estree | moderate | minimatch |
| @typescript-eslint/utils | moderate | @typescript-eslint/typescript-estree |
| @vitest/coverage-v8 | moderate | vitest |
| @vitest/mocker | moderate | [aviso](https://github.com/advisories/GHSA-82fw-gwwq-j7x9), [aviso](https://github.com/advisories/GHSA-qxg6-89mg-rqv8) |
| axios | high | [aviso](https://github.com/advisories/GHSA-vh66-26gq-q6x8), [aviso](https://github.com/advisories/GHSA-9fr6-4gfg-395g), [aviso](https://github.com/advisories/GHSA-c29m-xwm3-cm6r), [aviso](https://github.com/advisories/GHSA-mghh-pgcx-3jjj), [aviso](https://github.com/advisories/GHSA-x97p-jq2g-jp4f), [aviso](https://github.com/advisories/GHSA-3pq3-5fj3-cg6v), [aviso](https://github.com/advisories/GHSA-542g-h47m-68v8), [aviso](https://github.com/advisories/GHSA-j8rh-479h-cp32), [aviso](https://github.com/advisories/GHSA-4hqw-qxg8-jxx2), [aviso](https://github.com/advisories/GHSA-m8m8-qj5v-23w3), [aviso](https://github.com/advisories/GHSA-44g4-m2mj-wpvx), [aviso](https://github.com/advisories/GHSA-r4gj-5m52-g5wh), [aviso](https://github.com/advisories/GHSA-6746-99mh-37fc), [aviso](https://github.com/advisories/GHSA-26pv-57r2-4g6r) |
| brace-expansion | high | [aviso](https://github.com/advisories/GHSA-3jxr-9vmj-r5cp), [aviso](https://github.com/advisories/GHSA-mh99-v99m-4gvg), [aviso](https://github.com/advisories/GHSA-rgw5-rvv9-x895), [aviso](https://github.com/advisories/GHSA-q2hr-2g5m-vwhr), [aviso](https://github.com/advisories/GHSA-qhr7-859c-m2p7), [aviso](https://github.com/advisories/GHSA-6j4f-fj2g-mc7p) |
| cross-spawn | critical | [aviso](https://github.com/advisories/GHSA-ghv9-86vm-4v8m), [aviso](https://github.com/advisories/GHSA-m6qr-m48x-3xhh), [aviso](https://github.com/advisories/GHSA-w3gc-668g-rf8f) |
| dompurify | high | [aviso](https://github.com/advisories/GHSA-55q2-fjhq-7xh7), [aviso](https://github.com/advisories/GHSA-c2j3-45gr-mqc4), [aviso](https://github.com/advisories/GHSA-6688-9rhm-gjv2), [aviso](https://github.com/advisories/GHSA-c6gr-qvv4-5v3f), [aviso](https://github.com/advisories/GHSA-cg2g-xh64-v4q7), [aviso](https://github.com/advisories/GHSA-mrv2-3pqr-j5jr), [aviso](https://github.com/advisories/GHSA-qm7q-q8h9-jg8q), [aviso](https://github.com/advisories/GHSA-hrxw-jjj6-2g2j) |
| eslint | moderate | minimatch |
| follow-redirects | high | [aviso](https://github.com/advisories/GHSA-q3jh-wrc6-jgq8), [aviso](https://github.com/advisories/GHSA-8r9p-f939-6h3c), [aviso](https://github.com/advisories/GHSA-mrwp-f3q8-3g9p) |
| linkify-it | high | [aviso](https://github.com/advisories/GHSA-v245-v573-v5vm) |
| markdown-it | high | [aviso](https://github.com/advisories/GHSA-r7fv-28h4-cvq7), [aviso](https://github.com/advisories/GHSA-vfgh-jcmw-g37q), [aviso](https://github.com/advisories/GHSA-gfr2-rv44-r23c), [aviso](https://github.com/advisories/GHSA-253c-mchw-3w2r) |
| minimatch | moderate | [aviso](https://github.com/advisories/GHSA-g3hv-75wg-m249), [aviso](https://github.com/advisories/GHSA-c859-jr93-m5j4) |
| nanoid | high | [aviso](https://github.com/advisories/GHSA-28wg-ghj8-5hjv), [aviso](https://github.com/advisories/GHSA-2v37-7h3g-55p8) |
| parse5 | high | [aviso](https://github.com/advisories/GHSA-wp8c-jm64-5g84) |
| postcss | high | [aviso](https://github.com/advisories/GHSA-fxqj-rqcc-2cmp), [aviso](https://github.com/advisories/GHSA-r28c-9q8g-f849) |
| semver | moderate | [aviso](https://github.com/advisories/GHSA-rfgr-cjwv-66j6) |
| source-map-js | high | [aviso](https://github.com/advisories/GHSA-68fv-2mgg-jv7q) |
| typescript-eslint | moderate | @typescript-eslint/eslint-plugin, @typescript-eslint/parser, @typescript-eslint/typescript-estree, @typescript-eslint/utils |
| undici | high | [aviso](https://github.com/advisories/GHSA-8xcm-r25x-g524), [aviso](https://github.com/advisories/GHSA-4cwx-7wf7-3272), [aviso](https://github.com/advisories/GHSA-m8rv-5g2x-5cg5), [aviso](https://github.com/advisories/GHSA-jr45-8vmc-qm54), [aviso](https://github.com/advisories/GHSA-v3r7-h72x-cjcm), [aviso](https://github.com/advisories/GHSA-3wwx-pv8p-q78v), [aviso](https://github.com/advisories/GHSA-pmjh-fq2x-6v4x), [aviso](https://github.com/advisories/GHSA-r53p-7pc4-xj5r), [aviso](https://github.com/advisories/GHSA-rfgv-xxqx-mfg5), [aviso](https://github.com/advisories/GHSA-3xpg-4rpp-hhhm), [aviso](https://github.com/advisories/GHSA-2jfj-6hjv-fm6j), [aviso](https://github.com/advisories/GHSA-2gqq-gqf2-x968), [aviso](https://github.com/advisories/GHSA-w293-vg96-wgc3), [aviso](https://github.com/advisories/GHSA-8436-99hf-9mmv), [aviso](https://github.com/advisories/GHSA-rx4f-c7p8-82vq), [aviso](https://github.com/advisories/GHSA-4qv8-2p9j-2685), [aviso](https://github.com/advisories/GHSA-f72v-6w45-q472), [aviso](https://github.com/advisories/GHSA-xjj6-f33q-929c), [aviso](https://github.com/advisories/GHSA-4w7w-5xrc-9h26), [aviso](https://github.com/advisories/GHSA-2m5v-pch6-74hx), [aviso](https://github.com/advisories/GHSA-qrxm-fqhp-jwvm), [aviso](https://github.com/advisories/GHSA-9fm3-97px-rjf6), [aviso](https://github.com/advisories/GHSA-55wc-3pg8-jfw6) |
| vite | critical | [aviso](https://github.com/advisories/GHSA-698v-4r3x-3vcv), [aviso](https://github.com/advisories/GHSA-r825-w8mm-5pxw), [aviso](https://github.com/advisories/GHSA-587h-7wmj-h5pm), [aviso](https://github.com/advisories/GHSA-9jrq-w75r-8gcw), [aviso](https://github.com/advisories/GHSA-rq7h-c2jc-7f22), [aviso](https://github.com/advisories/GHSA-p4f5-76q4-ffq7) |
| vitest | moderate | @vitest/coverage-v8, @vitest/mocker, [aviso](https://github.com/advisories/GHSA-82fw-gwwq-j7x9) |
| zod | high | [aviso](https://github.com/advisories/GHSA-mrhx-c7xc-m3w5) |

### Python inicial

| Pacote | Avisos | Identificadores |
| --- | --- | --- |
| anyio | 2 | PYSEC-2026-4025, PYSEC-2026-4024 |
| certifi | 2 | PYSEC-2026-4320, PYSEC-2026-4320 |
| filelock | 36 | CVE-2026-112940, CVE-2026-112913, CVE-2026-112907, CVE-2026-112936, CVE-2026-112910, CVE-2026-112909, CVE-2026-112939, CVE-2026-112915, CVE-2026-112935, CVE-2026-144352, CVE-2026-144336, CVE-2026-144404, CVE-2026-144391, CVE-2026-144393, CVE-2026-144386, CVE-2026-144385, CVE-2026-144333, CVE-2026-144382, CVE-2026-144335, CVE-2026-144342, CVE-2026-144395, CVE-2026-144403, CVE-2026-144387, CVE-2026-144353, CVE-2026-144394, CVE-2026-144340, CVE-2026-144405, CVE-2026-144383, CVE-2026-144384, CVE-2026-144389, CVE-2026-144392, CVE-2026-144339, CVE-2026-144334, CVE-2026-144338, CVE-2026-144381, CVE-2026-144388 |
| fsspec | 1 | PYSEC-2026-4217 |
| idna | 2 | PYSEC-2026-215, PYSEC-2026-215 |
| pydantic-settings | 1 | CVE-2026-58203 |
| python-dotenv | 2 | PYSEC-2026-2270, PYSEC-2026-2270 |
| sentence-transformers | 1 | PYSEC-2026-4164 |
| setuptools | 3 | PYSEC-2026-3447, PYSEC-2026-3447, GHSA-xmj3-9gf7-h52w |
| starlette | 10 | PYSEC-2026-161, PYSEC-2026-161, PYSEC-2026-2281, PYSEC-2026-2280, PYSEC-2026-249, PYSEC-2026-248, PYSEC-2026-249, PYSEC-2026-248, PYSEC-2026-2281, PYSEC-2026-2280 |
| torch | 1 | PYSEC-2025-194 |
| transformers | 1 | CVE-2026-145808 |

## Python

A lista inicial misturava dependências diretas e transitivas. O novo pyproject separa aplicação, desenvolvimento e o extra semantic. A execução padrão usa hashing. A variante neural instala Torch, Transformers e Sentence Transformers.

| Pacote | Antes | Agora | Vínculo atual |
| --- | --- | --- | --- |
| alembic | — | 1.20.1 | direto |
| annotated-doc | 0.0.4 | 0.0.7 | transitivo |
| annotated-types | 0.7.0 | 0.8.0 | transitivo |
| anyio | 4.12.1 | 4.16.0 | direto |
| argon2-cffi | — | 25.1.0 | direto |
| argon2-cffi-bindings | — | 26.2.0 | transitivo |
| boolean-py | — | 5.0 | transitivo |
| cachecontrol | — | 0.15.0 | transitivo |
| certifi | 2026.1.4 | 2026.11.20 | transitivo |
| cffi | — | 2.1.1 | transitivo |
| charset-normalizer | — | 3.5.3 | transitivo |
| click | 8.4.1 | 8.5.1 | transitivo |
| cloudpickle | — | 3.1.3 | transitivo |
| colorama | 0.4.6 | 0.4.6 | transitivo |
| cuda-toolkit | — | 13.2.2 | transitivo |
| cyclonedx-python-lib | — | 11.14.0 | transitivo |
| defusedxml | — | 0.7.1 | transitivo |
| distro | 1.9.0 | — | removido |
| fastapi | 0.129.0 | 0.168.5 | direto |
| filelock | 3.29.3 | 4.7.0 | transitivo |
| fsspec | 2026.4.0 | 2026.9.0 | transitivo |
| greenlet | — | 3.5.6 | transitivo |
| gunicorn | 25.1.0 | — | removido |
| h11 | 0.16.0 | 0.16.0 | transitivo |
| hf-xet | 1.5.1 | 1.8.2 | transitivo |
| httpcore | 1.0.9 | — | removido |
| httpcore2 | — | 2.18.2 | transitivo |
| httptools | 0.7.1 | — | removido |
| httpx | 0.28.1 | — | removido |
| httpx2 | — | 2.18.2 | direto |
| httpx2-jsfetch | — | 1.0 | transitivo |
| huggingface-hub | 1.18.0 | 2.8.0 | transitivo |
| idna | 3.11 | 3.22 | transitivo |
| jinja2 | 3.1.6 | 3.1.6 | transitivo |
| jiter | 0.13.0 | 0.21.0 | transitivo |
| joblib | 1.5.3 | 1.6.0 | transitivo |
| kernels | — | 0.19.3 | transitivo |
| license-expression | — | 30.4.4 | transitivo |
| mako | — | 1.4.3 | transitivo |
| markdown-it-py | 4.2.0 | 4.4.0 | transitivo |
| markupsafe | — | 3.0.4 | transitivo |
| mdurl | 0.1.2 | 0.1.2 | transitivo |
| mpmath | 1.3.0 | 1.3.0 | transitivo |
| msgpack | — | 1.2.4 | transitivo |
| narwhals | 2.22.1 | 2.31.0 | transitivo |
| networkx | 3.6.1 | 3.7 | transitivo |
| numpy | 2.4.6 | 2.5.5 | transitivo |
| nvidia-cublas | — | 13.4.3.11 | transitivo |
| nvidia-cuda-cccl | — | 13.3.5.0.6 | transitivo |
| nvidia-cuda-cupti | — | 13.2.86 | transitivo |
| nvidia-cuda-nvrtc | — | 13.2.86 | transitivo |
| nvidia-cuda-runtime | — | 13.2.86 | transitivo |
| nvidia-cudnn-cu13 | — | 9.28.1.4 | transitivo |
| nvidia-cufft | — | 12.2.0.57 | transitivo |
| nvidia-cufile | — | 1.17.1.22 | transitivo |
| nvidia-cusolver | — | 12.2.0.11 | transitivo |
| nvidia-cusparse | — | 12.7.10.12 | transitivo |
| nvidia-cusparselt-cu13 | — | 0.8.1.post1 | transitivo |
| nvidia-nccl-cu13 | — | 2.32.3 | transitivo |
| nvidia-nvjitlink | — | 13.5.79 | transitivo |
| nvidia-nvshmem-cu13 | — | 3.8.0 | transitivo |
| nvidia-nvtx | — | 13.2.86 | transitivo |
| openai | 2.21.0 | 3.76.1 | direto |
| opentelemetry-api | — | 1.46.2 | transitivo |
| packageurl-python | — | 0.17.6 | transitivo |
| packaging | 26.0 | 26.4 | transitivo |
| pip | — | 26.3.1 | direto |
| pip-api | — | 0.0.35 | transitivo |
| pip-audit | — | 2.10.1 | direto |
| pip-requirements-parser | — | 32.0.1 | transitivo |
| platformdirs | — | 4.16.0 | transitivo |
| psycopg | — | 3.3.11 | direto |
| psycopg-binary | — | 3.3.11 | transitivo |
| py-serializable | — | 2.2.0 | transitivo |
| pycparser | — | 3.12 | transitivo |
| pydantic | 2.12.5 | 2.14.4 | direto |
| pydantic-core | 2.41.5 | 2.50.5 | transitivo |
| pydantic-settings | 2.12.0 | 2.16.4 | direto |
| pygments | 2.20.0 | 2.21.1 | transitivo |
| pyparsing | — | 3.3.4 | transitivo |
| python-dotenv | 1.2.1 | 1.2.5 | transitivo |
| python-multipart | — | 0.0.37 | direto |
| pyyaml | 6.0.3 | 6.0.5 | transitivo |
| redis | — | 8.2.1 | direto |
| regex | 2026.5.9 | 2026.12.25 | transitivo |
| requests | — | 2.34.2 | transitivo |
| rich | 15.0.0 | 15.0.0 | transitivo |
| ruff | 0.15.16 | 0.17.8 | direto |
| safetensors | 0.8.0 | 0.8.0 | transitivo |
| scikit-learn | 1.9.0 | 1.10.0 | transitivo |
| scipy | 1.17.1 | 1.18.1 | transitivo |
| sentence-transformers | 5.5.1 | 6.3.0 | direto |
| setuptools | 81.0.0 | 84.2.1 | transitivo |
| shellingham | 1.5.4 | 1.5.4 | transitivo |
| sniffio | 1.3.1 | 1.3.1 | transitivo |
| sortedcontainers | — | 2.4.0 | transitivo |
| sqlalchemy | — | 2.1.10 | direto |
| starlette | 0.52.1 | 1.11.2 | direto |
| sympy | 1.14.0 | 1.14.0 | transitivo |
| threadpoolctl | 3.6.0 | 3.8.0 | transitivo |
| tokenizers | 0.22.2 | 0.23.3 | transitivo |
| tomli | — | 2.5.0 | transitivo |
| tomli-w | — | 1.2.0 | transitivo |
| tomlkit | — | 0.15.3 | transitivo |
| torch | 2.12.0 | 2.16.0 | transitivo |
| tqdm | 4.67.3 | 4.70.2 | transitivo |
| transformers | 5.11.0 | 5.27.1 | transitivo |
| triton | — | 3.9.0 | transitivo |
| truststore | — | 0.10.5 | transitivo |
| ty | — | 1.5.0 | direto |
| typer | 0.25.1 | 0.30.1 | transitivo |
| typing-extensions | 4.15.0 | 4.16.0 | transitivo |
| typing-inspection | 0.4.2 | 0.4.5 | transitivo |
| tzdata | — | 2026.6 | transitivo |
| urllib3 | — | 2.8.1 | transitivo |
| uvicorn | 0.40.0 | 0.58.0 | direto |
| watchfiles | 1.1.1 | — | removido |
| websockets | 16.0 | — | removido |

## npm

A coluna ts7 identifica o alias do compilador oficial TypeScript 7. A versão 6 segue instalada para a API JavaScript do typescript-eslint. As dependências diretas iniciais eram axios, dompurify, markdown-it, zod, @eslint/js, @playwright/test, @types/markdown-it, @types/node, @vitest/coverage-v8, eslint, eslint-config-prettier, globals, jsdom, prettier, typescript, typescript-eslint, vite, vitest.

| Pacote | Antes | Agora | Vínculo atual |
| --- | --- | --- | --- |
| @asamuzakjp/css-color | 5.1.11 | — | removido |
| @asamuzakjp/dom-selector | 7.1.1 | — | removido |
| @asamuzakjp/generational-cache | 1.0.1 | — | removido |
| @asamuzakjp/nwsapi | 2.3.9 | — | removido |
| @babel/helper-string-parser | 7.29.7 | 7.29.20 | transitivo |
| @babel/helper-validator-identifier | 7.29.7 | 7.29.20 | transitivo |
| @babel/parser | 7.29.7 | 7.29.21 | transitivo |
| @babel/types | 7.29.7 | 7.29.20 | transitivo |
| @bcoe/v8-coverage | 1.0.2 | 1.0.2 | transitivo |
| @bramus/specificity | 2.4.2 | — | removido |
| @cacheable/memory | — | 2.2.2 | transitivo |
| @cacheable/utils | — | 2.5.2 | transitivo |
| @csstools/color-helpers | 6.0.2 | — | removido |
| @csstools/css-calc | 3.2.1 | — | removido |
| @csstools/css-color-parser | 4.1.8 | — | removido |
| @csstools/css-parser-algorithms | 4.0.0 | — | removido |
| @csstools/css-syntax-patches-for-csstree | 1.1.5 | — | removido |
| @csstools/css-tokenizer | 4.0.0 | — | removido |
| @emnapi/core | 1.10.0 | 1.11.3 | transitivo |
| @emnapi/runtime | 1.10.0 | 1.11.3 | transitivo |
| @emnapi/wasi-threads | 1.2.1 | 1.2.3 | transitivo |
| @eslint-community/eslint-utils | 4.9.1 | 4.10.1 | transitivo |
| @eslint-community/regexpp | 4.12.2 | 4.12.4 | transitivo |
| @eslint/config-array | 0.23.5 | 0.23.7 | transitivo |
| @eslint/config-helpers | 0.6.0 | 0.7.0 | transitivo |
| @eslint/core | 1.2.1 | 1.2.1 | transitivo |
| @eslint/js | 10.0.1 | 10.0.1 | direto |
| @eslint/object-schema | 3.0.5 | 3.0.5 | transitivo |
| @eslint/plugin-kit | 0.7.2 | 0.7.3 | transitivo |
| @exodus/bytes | 1.15.1 | 1.16.0 | transitivo |
| @humanfs/core | 0.19.2 | 0.19.2 | transitivo |
| @humanfs/node | 0.16.8 | 0.16.8 | transitivo |
| @humanfs/types | 0.15.0 | 0.15.0 | transitivo |
| @humanwhocodes/module-importer | 1.0.1 | 1.0.1 | transitivo |
| @humanwhocodes/retry | 0.4.3 | 0.4.3 | transitivo |
| @isaacs/nonrecursive-glob-match | — | 1.1.13 | transitivo |
| @jridgewell/gen-mapping | — | 0.3.13 | transitivo |
| @jridgewell/remapping | — | 2.3.5 | transitivo |
| @jridgewell/resolve-uri | 3.1.2 | 3.1.3 | transitivo |
| @jridgewell/sourcemap-codec | 1.5.5 | 1.6.0 | transitivo |
| @jridgewell/trace-mapping | 0.3.31 | 0.3.31 | transitivo |
| @keyv/bigmap | — | 1.3.1 | transitivo |
| @keyv/serialize | — | 1.1.1 | transitivo |
| @napi-rs/wasm-runtime | 1.1.5 | 1.2.2 | transitivo |
| @oxc-project/types | 0.133.0 | 0.164.0 | transitivo |
| @playwright/test | 1.61.0 | 1.66.1 | direto |
| @rolldown/binding-android-arm-eabi | — | 1.6.0 | transitivo |
| @rolldown/binding-android-arm64 | 1.0.3 | 1.6.0 | transitivo |
| @rolldown/binding-darwin-arm64 | 1.0.3 | 1.6.0 | transitivo |
| @rolldown/binding-darwin-x64 | 1.0.3 | 1.6.0 | transitivo |
| @rolldown/binding-freebsd-x64 | 1.0.3 | 1.6.0 | transitivo |
| @rolldown/binding-linux-arm-gnueabihf | 1.0.3 | 1.6.0 | transitivo |
| @rolldown/binding-linux-arm64-gnu | 1.0.3 | 1.6.0 | transitivo |
| @rolldown/binding-linux-arm64-musl | 1.0.3 | 1.6.0 | transitivo |
| @rolldown/binding-linux-ppc64-gnu | 1.0.3 | 1.6.0 | transitivo |
| @rolldown/binding-linux-s390x-gnu | 1.0.3 | 1.6.0 | transitivo |
| @rolldown/binding-linux-x64-gnu | 1.0.3 | 1.6.0 | transitivo |
| @rolldown/binding-linux-x64-musl | 1.0.3 | 1.6.0 | transitivo |
| @rolldown/binding-openharmony-arm64 | 1.0.3 | 1.6.0 | transitivo |
| @rolldown/binding-wasm32-wasi | 1.0.3 | 1.6.0 | transitivo |
| @rolldown/binding-win32-arm64-msvc | 1.0.3 | 1.6.0 | transitivo |
| @rolldown/binding-win32-x64-msvc | 1.0.3 | 1.6.0 | transitivo |
| @rolldown/pluginutils | 1.0.1 | 1.1.2 | transitivo |
| @standard-schema/spec | 1.1.0 | — | removido |
| @tailwindcss/node | — | 4.3.5 | transitivo |
| @tailwindcss/oxide | — | 4.3.5 | transitivo |
| @tailwindcss/oxide-android-arm64 | — | 4.3.5 | transitivo |
| @tailwindcss/oxide-darwin-arm64 | — | 4.3.5 | transitivo |
| @tailwindcss/oxide-darwin-x64 | — | 4.3.5 | transitivo |
| @tailwindcss/oxide-freebsd-x64 | — | 4.3.5 | transitivo |
| @tailwindcss/oxide-linux-arm-gnueabihf | — | 4.3.5 | transitivo |
| @tailwindcss/oxide-linux-arm64-gnu | — | 4.3.5 | transitivo |
| @tailwindcss/oxide-linux-arm64-musl | — | 4.3.5 | transitivo |
| @tailwindcss/oxide-linux-x64-gnu | — | 4.3.5 | transitivo |
| @tailwindcss/oxide-linux-x64-musl | — | 4.3.5 | transitivo |
| @tailwindcss/oxide-wasm32-wasi | — | 4.3.5 | transitivo |
| @tailwindcss/oxide-win32-arm64-msvc | — | 4.3.5 | transitivo |
| @tailwindcss/oxide-win32-x64-msvc | — | 4.3.5 | transitivo |
| @tailwindcss/vite | — | 4.3.5 | direto |
| @tybys/wasm-util | 0.10.2 | 0.10.3 | transitivo |
| @types/chai | 5.2.3 | 5.2.3 | transitivo |
| @types/debug | — | 4.1.13 | transitivo |
| @types/deep-eql | 4.0.2 | 4.0.2 | transitivo |
| @types/esrecurse | 4.3.1 | — | removido |
| @types/estree | 1.0.9 | 1.0.11 | transitivo |
| @types/estree-jsx | — | 1.0.5 | transitivo |
| @types/hast | — | 3.0.5 | transitivo |
| @types/json-schema | 7.0.15 | 7.0.15 | transitivo |
| @types/linkify-it | 5.0.0 | — | removido |
| @types/markdown-it | 14.1.2 | — | removido |
| @types/mdast | — | 4.0.4 | transitivo |
| @types/mdurl | 2.0.0 | — | removido |
| @types/ms | — | 2.1.0 | transitivo |
| @types/node | 26.0.0 | 26.6.12 | direto |
| @types/react | — | 19.3.4 | direto |
| @types/react-dom | — | 19.3.0 | direto |
| @types/trusted-types | 2.0.7 | — | removido |
| @types/unist | — | 2.0.11, 3.0.3 | transitivo |
| @typescript-eslint/eslint-plugin | 8.61.1 | 8.77.0 | transitivo |
| @typescript-eslint/parser | 8.61.1 | 8.77.0 | transitivo |
| @typescript-eslint/project-service | 8.61.1 | 8.77.0 | transitivo |
| @typescript-eslint/scope-manager | 8.61.1 | 8.77.0 | transitivo |
| @typescript-eslint/tsconfig-utils | 8.61.1 | 8.77.0 | transitivo |
| @typescript-eslint/type-utils | 8.61.1 | 8.77.0 | transitivo |
| @typescript-eslint/types | 8.61.1 | 8.77.0 | transitivo |
| @typescript-eslint/typescript-estree | 8.61.1 | 8.77.0 | transitivo |
| @typescript-eslint/utils | 8.61.1 | 8.77.0 | transitivo |
| @typescript-eslint/visitor-keys | 8.61.1 | 8.77.0 | transitivo |
| @typescript/typescript-aix-ppc64 | — | 7.1.2 | transitivo |
| @typescript/typescript-android-arm64 | — | 7.1.2 | transitivo |
| @typescript/typescript-darwin-arm64 | — | 7.1.2 | transitivo |
| @typescript/typescript-darwin-x64 | — | 7.1.2 | transitivo |
| @typescript/typescript-freebsd-arm64 | — | 7.1.2 | transitivo |
| @typescript/typescript-freebsd-x64 | — | 7.1.2 | transitivo |
| @typescript/typescript-linux-arm | — | 7.1.2 | transitivo |
| @typescript/typescript-linux-arm64 | — | 7.1.2 | transitivo |
| @typescript/typescript-linux-loong64 | — | 7.1.2 | transitivo |
| @typescript/typescript-linux-mips64el | — | 7.1.2 | transitivo |
| @typescript/typescript-linux-ppc64 | — | 7.1.2 | transitivo |
| @typescript/typescript-linux-riscv64 | — | 7.1.2 | transitivo |
| @typescript/typescript-linux-s390x | — | 7.1.2 | transitivo |
| @typescript/typescript-linux-x64 | — | 7.1.2 | transitivo |
| @typescript/typescript-netbsd-arm64 | — | 7.1.2 | transitivo |
| @typescript/typescript-netbsd-x64 | — | 7.1.2 | transitivo |
| @typescript/typescript-openbsd-arm64 | — | 7.1.2 | transitivo |
| @typescript/typescript-openbsd-x64 | — | 7.1.2 | transitivo |
| @typescript/typescript-sunos-x64 | — | 7.1.2 | transitivo |
| @typescript/typescript-win32-arm64 | — | 7.1.2 | transitivo |
| @typescript/typescript-win32-x64 | — | 7.1.2 | transitivo |
| @ungap/structured-clone | — | 1.4.1 | transitivo |
| @vitejs/plugin-react | — | 6.4.0 | direto |
| @vitest/coverage-v8 | 4.1.9 | 5.1.2 | direto |
| @vitest/expect | 4.1.9 | — | removido |
| @vitest/istanbul-lib-coverage | — | 2.2.0 | transitivo |
| @vitest/istanbul-lib-report | — | 2.2.0 | transitivo |
| @vitest/mocker | 4.1.9 | 5.1.2 | transitivo |
| @vitest/pretty-format | 4.1.9 | — | removido |
| @vitest/runner | 4.1.9 | — | removido |
| @vitest/snapshot | 4.1.9 | — | removido |
| @vitest/spy | 4.1.9 | 5.1.2 | transitivo |
| @vitest/utils | 4.1.9 | — | removido |
| acorn | 8.17.0 | 8.19.2 | transitivo |
| acorn-jsx | 5.3.2 | 5.3.2 | transitivo |
| agent-base | 6.0.2 | 6.0.2 | transitivo |
| ajv | 6.15.0 | 6.15.1 | transitivo |
| argparse | 2.0.1 | — | removido |
| assertion-error | 2.0.1 | 2.0.1 | transitivo |
| ast-v8-to-istanbul | 1.0.4 | 1.1.1 | transitivo |
| asynckit | 0.4.0 | 0.4.0 | transitivo |
| axios | 1.18.0 | 1.23.0 | direto |
| bail | — | 2.0.2 | transitivo |
| balanced-match | 4.0.4 | 4.0.4 | transitivo |
| bcp-47 | — | 3.0.1 | transitivo |
| bcp-47-match | — | 3.0.0 | transitivo |
| bidi-js | 1.0.3 | — | removido |
| brace-expansion | 5.0.6 | 5.1.6 | transitivo |
| cacheable | — | 2.6.0 | transitivo |
| call-bind-apply-helpers | 1.0.2 | 1.0.2 | transitivo |
| ccount | — | 2.0.1 | transitivo |
| chai | 6.2.2 | 6.3.0 | transitivo |
| character-entities | — | 2.0.2 | transitivo |
| character-entities-html4 | — | 2.1.0 | transitivo |
| character-entities-legacy | — | 3.0.0 | transitivo |
| character-reference-invalid | — | 2.0.1 | transitivo |
| combined-stream | 1.0.8 | 1.0.8 | transitivo |
| comma-separated-tokens | — | 2.0.3 | transitivo |
| convert-source-map | 2.0.0 | — | removido |
| cross-spawn | 7.0.6 | 7.1.2 | transitivo |
| css-tree | 3.2.1 | — | removido |
| csstype | — | 3.2.4 | transitivo |
| data-urls | 7.0.0 | 8.0.0 | transitivo |
| debug | 4.4.3 | 4.4.3 | transitivo |
| decimal.js | 10.6.0 | 10.6.0 | transitivo |
| decode-named-character-reference | — | 1.3.0 | transitivo |
| deep-is | 0.1.4 | 0.1.4 | transitivo |
| delayed-stream | 1.0.0 | 1.0.0 | transitivo |
| dequal | — | 2.0.3 | transitivo |
| detect-libc | 2.1.2 | 2.1.2 | transitivo |
| devlop | — | 1.1.0 | transitivo |
| dompurify | 3.4.11 | — | removido |
| dunder-proto | 1.0.1 | 1.0.1 | transitivo |
| enhanced-resolve | — | 5.27.3 | transitivo |
| entities | 4.5.0, 8.0.0 | 9.0.0 | transitivo |
| es-define-property | 1.0.1 | 1.0.1 | transitivo |
| es-errors | 1.3.0 | 1.3.0 | transitivo |
| es-module-lexer | 2.1.0 | 2.3.2 | transitivo |
| es-object-atoms | 1.1.2 | 1.1.2 | transitivo |
| es-set-tostringtag | 2.1.0 | 2.1.0 | transitivo |
| escape-string-regexp | 4.0.0 | 4.0.0, 5.0.0 | transitivo |
| eslint | 10.5.0 | 10.17.0 | direto |
| eslint-config-prettier | 10.1.8 | 10.2.0 | direto |
| eslint-scope | 9.1.2 | 9.1.3 | transitivo |
| eslint-visitor-keys | 3.4.3, 5.0.1 | 3.4.3, 5.0.1 | transitivo |
| espree | 11.2.0 | 11.2.0 | transitivo |
| esquery | 1.7.0 | 1.7.0 | transitivo |
| esrecurse | 4.3.0 | — | removido |
| estraverse | 5.3.0 | 5.3.0 | transitivo |
| estree-util-is-identifier-name | — | 3.0.0 | transitivo |
| estree-walker | 3.0.3 | 3.0.3 | transitivo |
| esutils | 2.0.3 | 2.0.3 | transitivo |
| eventsource-parser | — | 4.1.3 | direto |
| expect-type | 1.3.0 | 1.4.0 | transitivo |
| extend | — | 3.0.2 | transitivo |
| fast-deep-equal | 3.1.3 | 3.1.5 | transitivo |
| fast-json-stable-stringify | 2.1.0 | 2.1.0 | transitivo |
| fast-levenshtein | 2.0.6 | 2.0.6 | transitivo |
| fdir | 6.5.0 | 6.5.0 | transitivo |
| file-entry-cache | 8.0.0 | 11.1.7 | transitivo |
| find-up | 5.0.0 | 5.0.0 | transitivo |
| flat-cache | 4.0.1 | 6.1.25 | transitivo |
| flatted | 3.4.2 | 3.6.1 | transitivo |
| follow-redirects | 1.16.0 | 1.16.3 | transitivo |
| form-data | 4.0.6 | 4.0.7 | transitivo |
| fsevents | 2.3.2, 2.3.3 | 2.3.3 | transitivo |
| function-bind | 1.1.2 | 1.1.2 | transitivo |
| get-intrinsic | 1.3.0 | 1.3.0 | transitivo |
| get-proto | 1.0.1 | 1.0.1 | transitivo |
| glob-parent | 6.0.2 | 6.0.2 | transitivo |
| globals | 17.6.0 | 17.15.1 | direto |
| gopd | 1.2.0 | 1.2.0 | transitivo |
| graceful-fs | — | 4.2.12 | transitivo |
| has-flag | 4.0.0 | — | removido |
| has-symbols | 1.1.0 | 1.1.0 | transitivo |
| has-tostringtag | 1.0.2 | 1.0.2 | transitivo |
| hashery | — | 1.5.1, 3.0.6 | transitivo |
| hasown | 2.0.4 | 2.0.4 | transitivo |
| hast-util-to-jsx-runtime | — | 2.3.7 | transitivo |
| hast-util-whitespace | — | 3.0.0 | transitivo |
| hookified | — | 1.15.1, 3.3.1 | transitivo |
| html-encoding-sniffer | 6.0.0 | 7.0.0 | transitivo |
| html-escaper | 2.0.2 | — | removido |
| html-url-attributes | — | 3.0.1 | transitivo |
| https-proxy-agent | 5.0.1 | 5.0.1 | transitivo |
| ignore | 5.3.2, 7.0.5 | 5.3.2, 7.0.18 | transitivo |
| imurmurhash | 0.1.4 | 0.1.4 | transitivo |
| inline-style-parser | — | 0.2.10 | transitivo |
| is-alphabetical | — | 2.0.1 | transitivo |
| is-alphanumerical | — | 2.0.1 | transitivo |
| is-decimal | — | 2.0.1 | transitivo |
| is-extglob | 2.1.1 | 2.1.1 | transitivo |
| is-glob | 4.0.3 | 4.0.3 | transitivo |
| is-hexadecimal | — | 2.0.1 | transitivo |
| is-plain-obj | — | 4.1.0 | transitivo |
| is-potential-custom-element-name | 1.0.1 | 1.0.1 | transitivo |
| isexe | 2.0.0 | 2.0.0 | transitivo |
| istanbul-lib-coverage | 3.2.2 | — | removido |
| istanbul-lib-report | 3.0.1 | — | removido |
| istanbul-reports | 3.2.0 | — | removido |
| jiti | — | 2.7.0 | transitivo |
| js-tokens | 10.0.0 | 10.0.3 | transitivo |
| jsdom | 29.1.1 | 31.3.0 | direto |
| json-buffer | 3.0.1 | — | removido |
| json-schema-traverse | 0.4.1 | 0.4.1 | transitivo |
| json-stable-stringify-without-jsonify | 1.0.1 | 1.0.1 | transitivo |
| keyv | 4.5.4 | 5.6.0 | transitivo |
| levn | 0.4.1 | 0.4.1 | transitivo |
| lightningcss | 1.32.0 | 1.33.0 | transitivo |
| lightningcss-android-arm64 | 1.32.0 | 1.33.0 | transitivo |
| lightningcss-darwin-arm64 | 1.32.0 | 1.33.0 | transitivo |
| lightningcss-darwin-x64 | 1.32.0 | 1.33.0 | transitivo |
| lightningcss-freebsd-x64 | 1.32.0 | 1.33.0 | transitivo |
| lightningcss-linux-arm-gnueabihf | 1.32.0 | 1.33.0 | transitivo |
| lightningcss-linux-arm64-gnu | 1.32.0 | 1.33.0 | transitivo |
| lightningcss-linux-arm64-musl | 1.32.0 | 1.33.0 | transitivo |
| lightningcss-linux-x64-gnu | 1.32.0 | 1.33.0 | transitivo |
| lightningcss-linux-x64-musl | 1.32.0 | 1.33.0 | transitivo |
| lightningcss-win32-arm64-msvc | 1.32.0 | 1.33.0 | transitivo |
| lightningcss-win32-x64-msvc | 1.32.0 | 1.33.0 | transitivo |
| linkify-it | 5.0.1 | — | removido |
| locate-path | 6.0.0 | 6.0.0 | transitivo |
| longest-streak | — | 3.1.0 | transitivo |
| lru-cache | 11.5.1 | 11.6.8 | transitivo |
| lucide-react | — | 1.96.0 | direto |
| magic-string | 0.30.21 | 1.5.3 | transitivo |
| magicast | 0.5.3 | 0.5.5 | transitivo |
| make-dir | 4.0.0 | — | removido |
| markdown-it | 14.2.0 | — | removido |
| markdown-table | — | 3.1.0 | transitivo |
| math-intrinsics | 1.1.0 | 1.1.0 | transitivo |
| mdast-util-find-and-replace | — | 3.0.5 | transitivo |
| mdast-util-from-markdown | — | 2.1.0 | transitivo |
| mdast-util-gfm | — | 3.1.0 | transitivo |
| mdast-util-gfm-autolink-literal | — | 2.1.2 | transitivo |
| mdast-util-gfm-footnote | — | 2.1.0 | transitivo |
| mdast-util-gfm-strikethrough | — | 2.0.1 | transitivo |
| mdast-util-gfm-table | — | 2.0.1 | transitivo |
| mdast-util-gfm-task-list-item | — | 2.0.1 | transitivo |
| mdast-util-mdx-expression | — | 2.0.1 | transitivo |
| mdast-util-mdx-jsx | — | 3.2.2 | transitivo |
| mdast-util-mdxjs-esm | — | 2.0.1 | transitivo |
| mdast-util-phrasing | — | 4.1.0 | transitivo |
| mdast-util-to-hast | — | 13.2.2 | transitivo |
| mdast-util-to-markdown | — | 2.2.6 | transitivo |
| mdast-util-to-string | — | 4.0.0 | transitivo |
| mdn-data | 2.27.1 | — | removido |
| mdurl | 2.0.0 | — | removido |
| micromark | — | 4.0.3 | transitivo |
| micromark-core-commonmark | — | 2.0.4 | transitivo |
| micromark-extension-gfm | — | 3.0.0 | transitivo |
| micromark-extension-gfm-autolink-literal | — | 2.1.0 | transitivo |
| micromark-extension-gfm-footnote | — | 2.1.0 | transitivo |
| micromark-extension-gfm-strikethrough | — | 2.1.0 | transitivo |
| micromark-extension-gfm-table | — | 2.1.2 | transitivo |
| micromark-extension-gfm-tagfilter | — | 2.0.0 | transitivo |
| micromark-extension-gfm-task-list-item | — | 2.1.0 | transitivo |
| micromark-factory-destination | — | 2.0.1 | transitivo |
| micromark-factory-label | — | 2.0.1 | transitivo |
| micromark-factory-space | — | 2.1.0 | transitivo |
| micromark-factory-title | — | 2.0.1 | transitivo |
| micromark-factory-whitespace | — | 2.0.1 | transitivo |
| micromark-util-character | — | 2.1.1 | transitivo |
| micromark-util-chunked | — | 2.0.1 | transitivo |
| micromark-util-classify-character | — | 2.0.1 | transitivo |
| micromark-util-combine-extensions | — | 2.0.1 | transitivo |
| micromark-util-decode-numeric-character-reference | — | 2.0.2 | transitivo |
| micromark-util-decode-string | — | 2.0.1 | transitivo |
| micromark-util-edit-map | — | 1.0.0 | transitivo |
| micromark-util-encode | — | 2.0.1 | transitivo |
| micromark-util-html-tag-name | — | 2.0.1 | transitivo |
| micromark-util-normalize-identifier | — | 2.0.1 | transitivo |
| micromark-util-resolve-all | — | 2.0.1 | transitivo |
| micromark-util-sanitize-uri | — | 2.0.1 | transitivo |
| micromark-util-subtokenize | — | 2.1.0 | transitivo |
| micromark-util-symbol | — | 2.0.1 | transitivo |
| micromark-util-types | — | 2.0.3 | transitivo |
| mime-db | 1.52.0 | 1.52.0 | transitivo |
| mime-types | 2.1.35 | 2.1.35 | transitivo |
| minimatch | 10.2.5 | 11.0.27 | transitivo |
| ms | 2.1.3 | 2.1.3 | transitivo |
| nanoid | 3.3.13 | 3.3.20 | transitivo |
| napi-windows-process-start-time | — | 0.1.0 | transitivo |
| natural-compare | 1.4.0 | 1.4.0 | transitivo |
| obug | 2.1.3 | 3.0.0 | transitivo |
| optionator | 0.9.4 | 0.9.4 | transitivo |
| p-limit | 3.1.0 | 3.1.0 | transitivo |
| p-locate | 5.0.0 | 5.0.0 | transitivo |
| parse-entities | — | 4.0.2 | transitivo |
| parse5 | 8.0.1 | 8.1.1 | transitivo |
| parse5-parser-stream | — | 8.1.1 | transitivo |
| path-exists | 4.0.0 | 4.0.0 | transitivo |
| path-key | 3.1.1 | 3.1.1 | transitivo |
| pathe | 2.0.3 | — | removido |
| picocolors | 1.1.1 | 1.1.1 | transitivo |
| picomatch | 4.0.4 | 4.0.7 | transitivo |
| playwright | 1.61.0 | 1.66.1 | transitivo |
| playwright-core | 1.61.0 | 1.66.1 | transitivo |
| postcss | 8.5.15 | 8.5.35 | transitivo |
| prelude-ls | 1.2.1 | 1.2.1 | transitivo |
| prettier | 3.8.4 | 3.10.3 | direto |
| property-information | — | 7.2.0 | transitivo |
| proxy-from-env | 2.1.0 | — | removido |
| punycode | 2.3.1 | 2.3.1 | transitivo |
| punycode.js | 2.3.1 | — | removido |
| qified | — | 0.13.4 | transitivo |
| react | — | 19.3.1 | direto |
| react-dom | — | 19.3.1 | direto |
| react-markdown | — | 10.1.0 | direto |
| remark-gfm | — | 4.0.1 | direto |
| remark-parse | — | 11.0.0 | transitivo |
| remark-rehype | — | 11.1.2 | transitivo |
| remark-stringify | — | 11.0.0 | transitivo |
| require-from-string | 2.0.2 | — | removido |
| rolldown | 1.0.3 | 1.6.0 | transitivo |
| saxes | 6.0.0 | 6.0.0 | transitivo |
| scheduler | — | 0.28.0 | transitivo |
| semver | 7.8.5 | 7.8.6 | transitivo |
| shebang-command | 2.0.0 | 2.0.0 | transitivo |
| shebang-regex | 3.0.0 | 3.0.0 | transitivo |
| siginfo | 2.0.0 | — | removido |
| source-map-js | 1.2.1 | 1.3.0 | transitivo |
| space-separated-tokens | — | 2.0.2 | transitivo |
| stackback | 0.0.2 | — | removido |
| std-env | 4.1.0 | 4.3.0 | transitivo |
| stringify-entities | — | 4.0.5 | transitivo |
| style-to-object | — | 2.0.3 | transitivo |
| supports-color | 7.2.0 | — | removido |
| symbol-tree | 3.2.4 | — | removido |
| tailwindcss | — | 4.3.5 | direto |
| tapable | — | 2.3.6 | transitivo |
| tinybench | 2.9.0 | 6.2.6 | transitivo |
| tinyexec | 1.2.4 | 1.6.0 | transitivo |
| tinyglobby | 0.2.17 | 0.2.17 | transitivo |
| tinyrainbow | 3.1.0 | 3.2.1 | transitivo |
| tldts | 7.4.3 | 7.6.10 | transitivo |
| tldts-core | 7.4.3 | 7.6.10 | transitivo |
| tough-cookie | 6.0.1 | 6.1.1 | transitivo |
| tr46 | 6.0.0 | 7.0.0 | transitivo |
| trim-lines | — | 3.0.1 | transitivo |
| trough | — | 2.2.0 | transitivo |
| ts-api-utils | 2.5.0 | 2.5.0 | transitivo |
| ts7 | — | 7.1.2 | direto |
| tslib | 2.8.1 | 2.8.1 | transitivo |
| type-check | 0.4.0 | 0.4.0 | transitivo |
| typescript | 6.0.3 | 6.0.3 | direto |
| typescript-eslint | 8.61.1 | 8.77.0 | direto |
| uc.micro | 2.1.0 | — | removido |
| undici | 7.28.0 | 8.14.1 | transitivo |
| undici-types | 8.3.0 | 8.9.0 | transitivo |
| unified | — | 11.0.5 | transitivo |
| unist-util-is | — | 6.0.1 | transitivo |
| unist-util-position | — | 5.0.0 | transitivo |
| unist-util-stringify-position | — | 4.0.0 | transitivo |
| unist-util-visit | — | 5.2.0 | transitivo |
| unist-util-visit-parents | — | 6.1.0 | transitivo |
| uri-js | 4.4.1 | 4.4.1 | transitivo |
| vfile | — | 6.0.3 | transitivo |
| vfile-message | — | 4.0.4 | transitivo |
| vite | 8.0.16 | 8.4.6 | direto |
| vitest | 4.1.9 | 5.1.2 | direto |
| w3c-xmlserializer | 5.0.0 | 6.0.0 | transitivo |
| webidl-conversions | 8.0.1 | 8.0.1 | transitivo |
| whatwg-mimetype | 5.0.0 | 5.0.0 | transitivo |
| whatwg-url | 16.0.1 | 17.3.2 | transitivo |
| which | 2.0.2 | 2.0.2 | transitivo |
| why-is-node-running | 2.3.0 | 3.2.1 | transitivo |
| word-wrap | 1.2.5 | 1.2.5 | transitivo |
| xml-name-validator | 5.0.0 | 5.0.0 | transitivo |
| xmlchars | 2.2.0 | 2.2.0 | transitivo |
| yocto-queue | 0.1.0 | 0.1.0 | transitivo |
| zod | 4.4.3 | 4.6.7 | direto |
| zwitch | — | 2.0.4 | transitivo |

## Limites de atualização

Comparação feita com npm outdated --all e uv tree --locked --outdated --universal em 26/12/2026. A tabela descreve versões com sucessoras fora da resolução adotada. Exclui sugestões de peers opcionais ausentes. Um mesmo nome pode aparecer com mais de uma versão para atender consumidores diferentes.

### Frontend

A última coluna indica a dependência que exige a faixa, ou o pacote que distribui os binários junto de seu próprio artefato. Atualizar isoladamente esses componentes pode quebrar a API usada pelo consumidor ou invalidar o pacote distribuído. Atualize o consumidor quando ele ampliar a faixa ou republicar o conjunto. Refaça npm ci, build, testes e auditoria antes de adotar a nova árvore. No caso do TypeScript, o compilador 7 já roda no build pelo alias ts7. A API da versão 6 continua disponível para o lint.

| Pacote | Resolvido | Último | Consumidor e faixa solicitada |
| --- | --- | --- | --- |
| @babel/helper-string-parser | 7.29.20 | 8.1.8 | @babel/types ^7.29.20 |
| @babel/helper-validator-identifier | 7.29.20 | 8.1.8 | @babel/types ^7.29.20 |
| @babel/parser | 7.29.21 | 8.1.9 | magicast ^7.29.7 |
| @babel/types | 7.29.20 | 8.1.8 | @babel/parser ^7.29.20, magicast ^7.29.7 |
| @emnapi/wasi-threads | 1.2.3 | 2.3.0 | embutido por Tailwind Oxide |
| @humanfs/core | 0.19.2 | 0.20.0 | @humanfs/node ^0.19.2 |
| @humanfs/node | 0.16.8 | 0.17.0 | eslint ^0.16.8 |
| @humanfs/types | 0.15.0 | 0.16.0 | @humanfs/core ^0.15.0, @humanfs/node ^0.15.0 |
| @keyv/bigmap | 1.3.1 | 6.2.0 | @cacheable/memory ^1.3.1 |
| @napi-rs/wasm-runtime | 1.2.2 | 1.3.1 | embutido por Tailwind Oxide |
| @tybys/wasm-util | 0.10.3 | 0.11.3 | embutido por Tailwind Oxide |
| @types/unist | 2.0.11 | 3.0.3 | parse-entities ^2.0.0 |
| agent-base | 6.0.2 | 9.0.1 | https-proxy-agent 6 |
| ajv | 6.15.1 | 8.20.0 | eslint ^6.14.0 |
| asynckit | 0.4.0 | 0.5.0 | form-data ^0.4.0 |
| balanced-match | 4.0.4 | 5.0.2 | brace-expansion ^4.0.2 |
| cross-spawn | 7.1.2 | 8.0.0 | eslint ^7.0.6 |
| data-urls | 8.0.0 | 9.0.1 | jsdom ^8.0.0 |
| es-module-lexer | 2.3.2 | 3.0.6 | vitest ^2.3.2 |
| escape-string-regexp | 4.0.0 | 5.0.0 | eslint ^4.0.0 |
| eslint-visitor-keys | 3.4.3 | 5.0.1 | @eslint-community/eslint-utils ^3.4.3 |
| fast-levenshtein | 2.0.6 | 3.0.0 | optionator ^2.0.6 |
| find-up | 5.0.0 | 8.0.0 | eslint ^5.0.0 |
| glob-parent | 6.0.2 | 7.0.0 | eslint ^6.0.2 |
| hashery | 1.5.1 | 4.0.0 | @keyv/bigmap ^1.4.0 |
| hashery | 3.0.6 | 4.0.0 | @cacheable/utils ^3.0.2 |
| hookified | 1.15.1 | 3.3.1 | @keyv/bigmap ^1.15.0, hashery ^1.15.0 |
| https-proxy-agent | 5.0.1 | 9.1.1 | axios ^5.0.1 |
| ignore | 5.3.2 | 7.0.18 | eslint ^5.2.0 |
| inline-style-parser | 0.2.10 | 0.2.11 | style-to-object 0.2.10 |
| isexe | 2.0.0 | 4.0.0 | which ^2.0.0 |
| json-schema-traverse | 0.4.1 | 1.0.0 | ajv ^0.4.1 |
| keyv | 5.6.0 | 6.2.0 | @cacheable/memory ^5.6.0, @cacheable/utils ^5.6.0, @keyv/bigmap ^5.6.0, cacheable ^5.6.0 |
| locate-path | 6.0.0 | 8.0.0 | find-up ^6.0.0 |
| magicast | 0.5.5 | 0.6.0 | @vitest/coverage-v8 ^0.5.5 |
| mime-db | 1.52.0 | 1.54.0 | mime-types 1.52.0 |
| mime-types | 2.1.35 | 3.0.2 | form-data ^2.1.35 |
| nanoid | 3.3.20 | 6.0.2 | postcss ^3.3.20 |
| p-limit | 3.1.0 | 7.3.3 | p-locate ^3.0.2 |
| p-locate | 5.0.0 | 7.0.0 | locate-path ^5.0.0 |
| path-exists | 4.0.0 | 5.0.0 | find-up ^4.0.0 |
| path-key | 3.1.1 | 4.0.0 | cross-spawn ^3.1.0 |
| shebang-regex | 3.0.0 | 4.0.0 | shebang-command ^3.0.0 |
| tslib | 2.8.1 | 2.9.1 | embutido por Tailwind Oxide |
| typescript | 6.0.3 | 7.1.2 | typescript-eslint >=4.8.4 <6.1.0 |
| undici-types | 8.9.0 | 8.14.1 | @types/node ~8.9.0 |
| whatwg-mimetype | 5.0.0 | 7.0.0 | data-urls ^5.0.0, jsdom ^5.0.0 |
| which | 2.0.2 | 7.0.0 | cross-spawn ^2.0.1 |
| why-is-node-running | 3.2.1 | 3.2.3 | vitest 3.2.1 |
| yocto-queue | 0.1.0 | 1.2.2 | p-limit ^0.1.0 |

### Python opcional

As restrições de SymPy e Transformers protegem a compatibilidade da matemática simbólica e do formato dos tokenizadores. Os pacotes CUDA e NVIDIA aparecem no lock universal para o extra semântico em outras plataformas. Não foram instalados para executar a API Windows. Misturar versões de bibliotecas binárias pode impedir que o Torch carregue. Reavaliar com uma distribuição compatível dos consumidores, refazer o lock e repetir a importação, a avaliação de embeddings e os testes no sistema de destino.

| Pacote | Resolvido | Último | Restrição |
| --- | --- | --- | --- |
| cuda-toolkit | 13.2.2 | 13.5.1 | conjunto CUDA de torch 2.16.0 |
| mpmath | 1.3.0 | 1.4.1 | sympy 1.14.0 requer <1.4 |
| nvidia-cublas | 13.4.3.11 | 13.11.0.59 | conjunto CUDA de torch 2.16.0 |
| nvidia-cuda-cupti | 13.2.86 | 13.5.76 | conjunto CUDA de torch 2.16.0 |
| nvidia-cuda-nvrtc | 13.2.86 | 13.5.79 | conjunto CUDA de torch 2.16.0 |
| nvidia-cuda-runtime | 13.2.86 | 13.5.76 | conjunto CUDA de torch 2.16.0 |
| nvidia-cudnn-cu13 | 9.28.1.4 | 9.29.0.40 | conjunto CUDA de torch 2.16.0 |
| nvidia-cufft | 12.2.0.57 | 12.5.0.65 | conjunto CUDA de torch 2.16.0 |
| nvidia-cufile | 1.17.1.22 | 1.20.1.14 | conjunto CUDA de torch 2.16.0 |
| nvidia-cusolver | 12.2.0.11 | 12.4.2.4 | conjunto CUDA de torch 2.16.0 |
| nvidia-cusparse | 12.7.10.12 | 12.9.8.2 | conjunto CUDA de torch 2.16.0 |
| nvidia-cusparselt-cu13 | 0.8.1.post1 | 0.10.0 | conjunto CUDA de torch 2.16.0 |
| nvidia-nccl-cu13 | 2.32.3 | 2.32.7 | conjunto CUDA de torch 2.16.0 |
| nvidia-nvshmem-cu13 | 3.8.0 | 3.9.1 | conjunto CUDA de torch 2.16.0 |
| nvidia-nvtx | 13.2.86 | 13.5.76 | conjunto CUDA de torch 2.16.0 |
| tokenizers | 0.23.3 | 1.0.1 | transformers 5.27.1 requer >=0.23.1 e <0.24 |

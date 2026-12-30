# Corvino ZRAM — diagnóstico / diagnostic candidate

Copyright (c) 2026 Shadow (ShadCorvino). MIT.

**Somente leitura. Esta é uma ferramenta de diagnóstico, não o instalador persistente original.**
Não altera swap, módulos, serviço, partição, boot, sysfs ou configuração de memória; não precisa de root. Não promete FPS nem evita toda falta de memória.

## Português

ZRAM é uma área de swap comprimida **na própria RAM**. A capacidade lógica configurada de 384 MiB não significa 384 MiB de RAM física adicional. Compressão pode reduzir pressão de memória, mas usa RAM e CPU e depende do conteúdo. O algoritmo de referência do experimento anterior era `lzo-rle`. Isso **não é uma recomendação universal** para outros consoles.

OOM (Out Of Memory): quando o Linux fica sem memória para satisfazer uma alocação, pode encerrar processos. `oom_kill` é o contador acumulado desde o boot (quando o kernel o disponibiliza); compare antes e depois da sessão, sem inferir FPS. Um zero não garante que todo travamento seja de memória nem que nunca haja OOM. Um valor ausente é desconhecido, não zero.

O modo Foco é independente: este programa não para EmulationStation, não muda prioridades e não ativa nem instala Foco.

### Uso

```sh
python3 zram_status.py
python3 zram_status.py plan
python3 zram_status.py status --json
python3 zram_status.py plan --lang en
```

- **status**: lista memória disponível, swap, algoritmo/capacidade lógica e RAM efetivamente usada por zram quando disponíveis, demais swaps e contador OOM.
- **plan**: compara com a referência experimental de 384 MiB/lzo-rle e indica preservar, revisar ou falta de evidência. Nunca executa alterações.
- `--json`: gera saída estruturada na tela; sem gravação automática. Nomes de arquivos privados de swap não são mostrados. Não publique o diagnóstico real sem revisar os dados do dispositivo.
- `apply` e `undo`: bloqueados com código de saída 2. Não foi validada a identidade exata (modelo, device-tree, kernel completo) necessária para um instalador seguro. Não existe instalador persistente neste pacote.

### Revisão futura (especificação, não comandos)

1. Obter modelo/compatível e release completo do kernel em modo somente leitura, confirmar firmware e serviço existente. Verificar se o zram original já funciona e quais swaps estão ativas.
2. Se já houver a referência ativa, manter. Se houver qualquer swap/zram existente, estado desconhecido, memória insuficiente ou algoritmo indisponível, não tocar. Jamais resetar ou reconfigurar um dispositivo existente.
3. Uma futura implementação de teste temporário só poderia selecionar **um novo dispositivo comprovadamente ocioso, não inicializado e não usado por outro serviço**, com identidade/montagem validada, limite definido, confirmação explícita e journal de propriedade. Revalidar todas as condições antes de cada etapa. Rever a política de permissões e comportamento real do controlador. Nunca mudar boot, criar swap automaticamente ou interromper swap alheia. A implementação e testes não fazem parte deste candidato.
4. Um eventual undo só poderia considerar o dispositivo próprio comprovadamente ocioso e sem páginas usadas, mediante nova revisão de segurança; não usar swapoff em swap ativa/ocupada. Persistência exigiria recuperação/revisão do instalador original e teste físico independente, com backups e opção de retorno.

## English

ZRAM is compressed swap **inside RAM**. A logical 384 MiB zram device is not an additional 384 MiB of physical RAM. Compression costs CPU and memory; its benefits depend on workload. The previous experimental reference was 384 MiB using `lzo-rle`, not a universal recommendation. OOM is the kernel's out-of-memory handling; `oom_kill` is cumulative since boot, when exposed. Compare before and after a session. Missing metrics are unknown, not zero. No FPS or crash-prevention guarantee.

Focus mode is separate; this utility never stops the frontend or changes priorities.

```sh
python3 zram_status.py status --lang en
python3 zram_status.py plan --lang en --json
```

The default is read-only status. The plan compares against the experimental reference, and always preserves existing swap/zram. `apply` and `undo` explicitly return exit code 2 without making changes: exact device-tree/kernel identity has not been reviewed. There is no persistent installer or temporary write path in this source candidate. Future work must validate a new, unused device, reject all ambiguous/active/initialized states, journal ownership, avoid unsafe swapoff and avoid boot changes. Real-device identity and existing configuration must be independently reviewed first.

## Testes / Tests

Run `python3 -m unittest -v test_zram_status`. The CLI entry function is exercised with mocked proc/sys directories under temporary fixture roots. No real-device write, root, driver, firmware or system service operations. Tests cover read-only default, target, active/initialized/foreign swap, missing/invalid data, unmatched device observations, unsupported algorithms, OOM counters, privacy of other swap paths, English output, blocked apply/undo, and before/after byte equality. Hardware performance or compatibility is not certified by these tests.

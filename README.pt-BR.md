# ORCA Context Handoff

[English](README.md) · [Arquitetura](docs/ARCHITECTURE.md) · [Demonstração](docs/DEMO.md)

Continuidade entre sessões de agentes, checkpoints verificáveis e recuperação de trabalho, com adaptadores para Claude Code e Codex. Projeto público em estágio inicial, controlador Python 3.0.0 sem dependências externas.

## Experimentar

Requer Python 3.10+ e Git:

```bash
git clone https://github.com/IsmaelCaetano/orca-context-handoff.git
cd orca-context-handoff
python -m unittest discover -s tests -v
python examples/handoff_demo.py --output ../orca-demo
```

Use uma pasta nova. A demonstração roda dois processos Python reais em workspace isolado. **Orca, LLMs e telemetria são simulados**; não há chamadas pagas. O resultado fica em `DEMO_RESULT.json` e os eventos em `.orca/handoff/events.jsonl`.

## Garantias e limites

O controlador grava estado atomicamente, verifica hashes, aguarda ACK do sucessor e confirmação do encerramento do terminal de origem. Falta de checkpoint, mudança de workspace, ACK ausente ou fechamento incerto bloqueiam a transferência. O lock serializa o estado do controlador; os agentes ainda precisam cooperar e respeitar permissões do host.

Contexto ocupado não é cota do plano. Para janela efetiva de 1M, checkpoint em 400k, preparação em 450k e alvo próximo de 500k, com teto de política de 600k. Janelas menores antecipam esses valores; não são limites oficiais nem garantia entre amostras. Sem telemetria confiável, o gate bloqueia.

O sucessor automático usa o **mesmo agente configurado**. Troca de provedor por esgotamento de cota está nas orientações do maestro, mas não foi implementada no controlador Python. Gemini e Antigravity dependem de entrada normalizada ou protocolo manual.

## Instalação real

Copie `skills/orca-context-handoff` para `.claude/skills/` no Claude Code ou `.agents/skills/` no Codex/Antigravity. Preserve configurações existentes. Siga [ativação do controlador](skills/orca-context-handoff/references/automatico.md), confirme comandos/modelos disponíveis e teste em projeto descartável. O download não instala hooks nem ativa um controlador sozinho.

Não houve homologação real Orca/Claude Code nesta preparação. Workers independentes devem usar worktrees separadas; o digest não é isolamento de sistema operacional. Checkpoint não substitui backup do código.

[Contribuição](CONTRIBUTING.md) · [Segurança](SECURITY.md) · [Roadmap](ROADMAP.md) · [Histórico](CHANGELOG.md) · [Proveniência](docs/PROVENANCE.md)

O trabalho original do projeto é distribuído sob a [licença MIT](LICENSE), adicionada com autorização do proprietário. Materiais de terceiros preservam seus termos próprios; consulte [proveniência](docs/PROVENANCE.md).

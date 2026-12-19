# Presets

* **Perfis de edição** (o preset principal): `CONFIG/profiles/` — `entertainment`, `gameplay`, `cinematic`,
  `documentary`, `animation`, `horror` + plataforma `shorts` / `youtube`, todos herdando `_base.yaml`.
  Para criar um preset próprio, copie um perfil (ex.: `cp CONFIG/profiles/gameplay.yaml CONFIG/profiles/meu_canal.yaml`),
  ajuste e use `--profile meu_canal`.
* **Receitas** (`recipes.yaml`): combinações prontas de efeitos com propósito, aplicadas num instante:
  `--recipe impact_moment@5.2`. Para criar uma receita, adicione um bloco no YAML (os tipos de item estão
  documentados no topo do arquivo).
* **Legendas**: `CONFIG/caption_styles.yaml` · **Exportação**: `CONFIG/export_presets.yaml` ·
  **Transições**: `TRANSITIONS/catalog.yaml`.

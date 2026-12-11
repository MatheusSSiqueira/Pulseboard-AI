# Contribuindo

Usamos **GitHub Flow**:

1. `git switch -c feat/minha-ideia` a partir de `main` (prefixos: `feat/`, `fix/`, `docs/`, `chore/`).
2. Commits no padrão [Conventional Commits](https://www.conventionalcommits.org/pt-br/).
3. `make lint test` localmente.
4. Abra um Pull Request preenchendo o template; o CI precisa ficar verde.
5. Após aprovação: *squash merge* e a branch é apagada.

Nunca commite `.env`, chaves ou tokens.

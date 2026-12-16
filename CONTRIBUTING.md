# Contribuindo

Usamos **GitHub Flow com branch `develop`** para integrar contribuições antes de promover para `main`:

1. Atualize `develop` e crie sua branch a partir dela:
   ```bash
   git switch develop && git pull origin develop
   git switch -c feat/minha-ideia   # prefixos: feat/, fix/, docs/, chore/
   ```
2. Commits no padrão [Conventional Commits](https://www.conventionalcommits.org/pt-br/).
3. Rode `make lint test` localmente.
4. Abra um Pull Request mirando em **`develop`** preenchendo o template; CI e CodeQL precisam ficar verdes.
5. Após aprovação: *squash merge* em `develop` e a branch temporária é apagada. Quando estável, `develop` é promovida para `main` via PR.

Nunca commite `.env`, chaves ou tokens.

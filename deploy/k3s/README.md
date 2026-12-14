# Entrega do Portfólio no k3s

O workflow [Portfolio · Release to k3s](../../.github/workflows/k3s-release.yml) reaproveita o CI do Portfólio e roda em alterações relevantes na `main`. A fila `portfolio-k3s-release` executa uma entrega por vez. O runner do homelab testa, monta e publica as imagens. O GitHub grava os digests em Git e o Argo CD aplica esta pasta.

O ApplicationSet `portfolio` gera a aplicação `portfolio-preview`. Os manifestos usam nomes lógicos que a plataforma associa ao registry privado. O ambiente de Actions `k3s-preview` guarda as credenciais do registry. A chave da OpenAI fica no Secret `portfolio-rag` do Kubernetes.

O deploy do k3s pode ser reprocessado manualmente em Actions. Para reverter uma release, reverta o commit que alterou os digests nesta pasta.

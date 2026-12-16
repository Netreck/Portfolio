# Entrega do Portfólio no k3s

O workflow [Portfolio · Release to k3s](../../.github/workflows/k3s-release.yml) atende `main` e `Dev`. Cada ambiente tem fila e cache próprios. O plano compara o contexto de cada imagem com o commit registrado no respectivo Deployment. Mudanças acumuladas desde a última publicação entram juntas, mesmo depois de um build com falha.

- Web inclui o site, o Containerfile e o Nginx do K3s. Os testes e a compilação rodam uma vez durante o build da imagem.
- RAG inclui código, testes, documentos de entrada, dependências e preparação do índice. O banco vetorial gerado fica fora do contexto.
- Uma mudança no script comum de build afeta as duas imagens. Somente os componentes selecionados recebem novos digests e passam pela verificação de rollout. A promoção espera todos os testes e descarta versões superadas.
- Para reconstruir manualmente, selecione a branch, marque `rebuild` e escolha `web`, `rag` ou `both`. Componentes com alterações pendentes também entram. Para reverter uma versão, reverta o commit que alterou o digest.

O ApplicationSet `portfolio` gera a aplicação `portfolio-preview`. Os manifestos usam nomes lógicos que a plataforma associa ao registry privado. O ambiente de Actions `k3s-preview` guarda as credenciais do registry. A chave da OpenAI fica no Secret `portfolio-rag` do Kubernetes.

# Portfólio Dev

O workflow [Portfolio · Release to k3s](../../.github/workflows/k3s-release.yml) atende `main` e `Dev`. Cada ambiente tem fila e cache próprios. O plano compara o contexto de cada imagem com o commit registrado no respectivo Deployment. Mudanças acumuladas desde a última publicação entram juntas, mesmo depois de um build com falha.

- Web inclui o site, o Containerfile e o Nginx do K3s. Os testes e a compilação rodam uma vez durante o build da imagem.
- RAG inclui código, testes, documentos de entrada, dependências e preparação do índice. O banco vetorial gerado fica fora do contexto.
- Uma mudança no script comum de build afeta as duas imagens. Somente os componentes selecionados recebem novos digests e passam pela verificação de rollout. A promoção espera todos os testes e descarta versões superadas.
- Para reconstruir manualmente, selecione a branch, marque `rebuild` e escolha `web`, `rag` ou `both`. Componentes com alterações pendentes também entram. Para reverter uma versão, reverta o commit que alterou o digest.

Para abrir a aplicação pela rede privada, mantenha este comando em execução:

```bash
ssh -o ExitOnForwardFailure=yes -L 18080:127.0.0.1:18080 netreck@10.10.20.24 'sudo k3s kubectl -n kube-system port-forward --address=127.0.0.1 svc/traefik 18080:80'
```

Abra [Portfolio Dev](http://portfolio-dev.localhost:18080). O Ingress encaminha o site e a API do RAG pelo mesmo endereço.

O índice do RAG fica no PVC de Dev. Para o chat, configure `OPENAI_API_KEY` no Secret `portfolio-rag` do namespace `portfolio-dev` e reinicie o Deployment `portfolio-rag` desse namespace.

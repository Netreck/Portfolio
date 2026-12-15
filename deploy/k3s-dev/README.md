# Portfólio Dev

A branch `Dev` aciona o workflow **Dev CI/CD** a cada push, inclusive os merges. Mudanças no código e no pipeline geram imagens novas. O workflow grava os digests nesta pasta, e o Argo CD sincroniza a aplicação `portfolio-dev` no namespace de mesmo nome.

Para abrir a aplicação pela rede privada, mantenha este comando em execução:

```bash
ssh -o ExitOnForwardFailure=yes -L 18080:127.0.0.1:18080 netreck@10.10.20.24 'sudo k3s kubectl -n kube-system port-forward --address=127.0.0.1 svc/traefik 18080:80'
```

Abra [Portfolio Dev](http://portfolio-dev.localhost:18080). O Ingress encaminha o site e a API do RAG pelo mesmo endereço.

O índice do RAG fica no PVC de Dev. Para o chat, configure `OPENAI_API_KEY` no Secret `portfolio-rag` do namespace `portfolio-dev` e reinicie o Deployment `portfolio-rag` desse namespace.

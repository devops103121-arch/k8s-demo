# k8s-demo: Helm templates, then GitOps with Argo CD

A small Flask app deployed to minikube on macOS with a Helm chart.

```
app/                  Flask app and Dockerfile
helm/demo-app/        Chart.yaml, values, templates
argocd/               Argo CD Application
packages/             Packaged chart (.tgz)
```

Run all commands from the repo root.

## 0. Setup (do this before the session)

```bash
brew install --cask docker      # then start Docker Desktop
brew install minikube kubectl helm hey

minikube start --driver=docker --cpus=4 --memory=6144
minikube addons enable metrics-server

helm repo add traefik https://traefik.github.io/charts
helm repo update
helm install traefik traefik/traefik -n traefik --create-namespace
```

Give Docker Desktop at least 8 GB (Settings > Resources).

In a second terminal, keep this running (it asks for your password):

```bash
minikube tunnel
```

Add the host name once:

```bash
echo "127.0.0.1 demo.local" | sudo tee -a /etc/hosts
```

## 1. The Docker image

```bash
docker build -t demo-app:1.0.0 app/
docker run --rm -d -p 8080:8080 --name demo demo-app:1.0.0
curl localhost:8080/info
docker stop demo
minikube image load demo-app:1.0.0
```

## 2. Templates, then install

**Talking point:** templates + values = plain Kubernetes YAML.

```bash
helm lint helm/demo-app -f helm/demo-app/values-dev.yaml
helm template demo-app helm/demo-app -f helm/demo-app/values-dev.yaml
helm install demo-app helm/demo-app -n dev --create-namespace -f helm/demo-app/values-dev.yaml

kubectl -n dev get deploy,pod,svc,cm,hpa,ingress
```

Open http://demo.local

## 3. Edit, upgrade, roll back

In `helm/demo-app/values-dev.yaml` change `APP_MESSAGE` and `APP_COLOR` (try `"#7a1f5c"`).

```bash
helm upgrade demo-app helm/demo-app -n dev -f helm/demo-app/values-dev.yaml
kubectl -n dev rollout status deploy/demo-app
helm history demo-app -n dev
helm rollback demo-app 1 -n dev
```

**Talking point:** the pods restart because of the `checksum/config` annotation in `deployment.yaml`.

Override one value without editing a file:

```bash
helm template demo-app helm/demo-app --set autoscaling.enabled=false --set replicaCount=3
```

Notice that the HPA disappears and `replicas: 3` appears.

## 4. Autoscaling

Terminal A:

```bash
kubectl -n dev get hpa demo-app -w
```

Terminal B (needs the tunnel):

```bash
hey -z 3m -c 20 http://demo.local/load
```

Pods grow from 2 towards 6. About a minute or more after the load stops, they shrink again.
If the target shows `<unknown>`, wait a minute for metrics-server.

## 5. Package the chart

```bash
helm package helm/demo-app -d packages/
helm show chart packages/demo-app-0.1.0.tgz
```

Anyone can install that single file: `helm install demo-app packages/demo-app-0.1.0.tgz -n dev`

## 6. GitOps with Argo CD

Remove the manual release first, so only one tool owns the resources:

```bash
helm uninstall demo-app -n dev
```

Install Argo CD:

```bash
kubectl create namespace argocd
kubectl apply -n argocd --server-side --force-conflicts \
  -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
kubectl -n argocd rollout status deploy/argocd-server
```

Open the UI at https://localhost:8443 (user `admin`):

```bash
kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath='{.data.password}' | base64 -d; echo
kubectl -n argocd port-forward svc/argocd-server 8443:443
```

Create the application (in another terminal):

```bash
kubectl apply -f argocd/application.yaml
```

Then show:

1. **Git drives the cluster:** edit `values-dev.yaml`, `git commit`, `git push`. Press Refresh in the UI, or wait a few minutes.
2. **Self-heal:** `kubectl -n dev delete svc demo-app`. Argo CD puts it back.

`helm list` will not show this app: Argo CD renders the chart itself and applies the YAML.

## Cleanup

```bash
minikube delete
```

This repo is public. Do not commit passwords or tokens.

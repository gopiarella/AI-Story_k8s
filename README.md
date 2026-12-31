# AI Story Generator

Flask story generation app packaged as a Docker image and deployed to Amazon EKS.

## CI/CD behavior

- Pull requests to `main` or `develop` run unit, API, and integration tests. They do not receive AWS credentials or build/publish a container image.
- Pushing to `develop` runs the same tests, builds one image, fails the deployment if Grype finds high or critical vulnerabilities, health-checks that image, then tags and pushes the same image to ECR. It deploys that ECR image to the `development` GitHub environment in the `ai-story-generator-dev` namespace and checks `/healthz`.
- Pushing to `main` runs the same checks and image flow, then deploys the ECR image to the existing `production` GitHub environment and `ai-story-generator` namespace. A test, vulnerability scan, container check, or deployment smoke-test failure stops subsequent workflow stages.
- The EKS workload reads the Gemini API key from a Kubernetes Secret. The pipeline synchronizes it from GitHub Actions secrets on each deployment.

## Running tests

Install the application and test dependencies and run all test groups with:

```sh
python -m pip install -r requirements-dev.txt
pytest -q tests
```

Unit, Flask test-client API, and application integration tests are organized under `tests/unit`, `tests/api`, and `tests/integration`. Gemini requests are mocked; no Gemini API key or external network access is needed.

## AWS and GitHub setup

Create an ECR repository and an EKS cluster first. Install the F5 NGINX Ingress Controller in the cluster with an externally reachable `LoadBalancer` service. The app Ingress uses class `nginx`, accepts requests without a host name, and serves HTTP without a TLS certificate. Open the controller's external address with `http://`. The EKS worker node IAM role must have permission to pull images from the ECR repository.

Install the controller with Helm (run once per cluster):

```sh
helm upgrade --install nginx-ingress oci://ghcr.io/nginx/charts/nginx-ingress \
  --version 2.9.2 \
  --namespace nginx-ingress --create-namespace \
  --set controller.service.type=LoadBalancer
```

Wait for the controller Service to receive an external address with `kubectl get service -n nginx-ingress`, then open that address with `http://`. No DNS name or certificate is needed.

The deployment applies `k8s/hpa.yaml`, which keeps 2 to 10 pods and targets 70% average CPU utilization. Ensure the EKS cluster has Metrics Server installed and reporting resource metrics; without it, HPA cannot calculate CPU utilization. The deployment's CPU request (100m per pod) is used as the utilization baseline. Check scaling with `kubectl get hpa -n ai-story-generator` (or `ai-story-generator-dev` for development).

Configure the following variables on both the GitHub `development` and `production` environments. Use the development EKS cluster values for `development` and the existing cluster values for `production`:

| Variable | Value |
| --- | --- |
| `AWS_REGION` | AWS region containing ECR and EKS, such as `ap-south-1` |
| `ECR_REPOSITORY` | Existing ECR repository name |
| `EKS_CLUSTER_NAME` | Existing EKS cluster name |

Configure these secrets on both environments (or use appropriately scoped repository secrets):

| Secret | Value |
| --- | --- |
| `AWS_ACCESS_KEY_ID` | Access key ID for the IAM principal used by GitHub Actions |
| `AWS_SECRET_ACCESS_KEY` | Secret access key for that IAM principal |
| `GEMINI_API_KEY` | Gemini API key |

Give the IAM principal only the ECR login and image push permissions for the selected repository, `eks:DescribeCluster`, and Kubernetes access to apply resources in the cluster. Add the principal to the EKS cluster access entries (or equivalent Kubernetes authentication configuration) with permissions to manage the app namespace, deployments, services, config maps, secrets, and ingress resources. Use a dedicated deployment principal and rotate its keys regularly.

## Kubernetes resources

- `k8s/namespace.yaml` creates the namespace.
- `k8s/secrets.yaml.example` documents the Secret shape; do not apply it with placeholder values.
- `k8s/deployment.yaml` runs non-root app replicas with health checks and CPU/memory requests and limits.
- `k8s/hpa.yaml` scales the deployment from 2 to 10 replicas based on CPU utilization.
- `k8s/service.yaml` exposes the replicas inside the cluster.
- `k8s/ingress.yaml` routes hostless HTTP traffic from the NGINX Ingress Controller to the service.

## Local Docker run

Build the image with `docker build -t ai-story-generator .`, then run it with the required environment values:

```sh
docker run --rm -p 8080:8080 \
  -e GEMINI_API_KEY="$GEMINI_API_KEY" \
  ai-story-generator
```

Open `http://localhost:8080`. The `/healthz` endpoint is used by Kubernetes probes.

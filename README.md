# AI Story Generator

Flask story generation app packaged as a Docker image and deployed to Amazon EKS.

## CI/CD behavior

- Opening or updating a pull request to `main` runs a Docker build. Pull request jobs do not receive AWS credentials and do not publish or deploy images.
- Pushing a merge commit to `main` builds the image, pushes it to ECR with the commit SHA as its tag, and rolls that image out to EKS.
- The EKS workload reads the Gemini API key from a Kubernetes Secret. The pipeline synchronizes it from GitHub Actions secrets on each deployment.

## AWS and GitHub setup

Create an ECR repository and an EKS cluster first. Install the F5 NGINX Ingress Controller in the cluster with an externally reachable `LoadBalancer` service. The app Ingress uses class `nginx` and routes traffic through that controller. The EKS worker node IAM role must have permission to pull images from the ECR repository.

Install the controller with Helm (run once per cluster):

```sh
helm upgrade --install nginx-ingress oci://ghcr.io/nginx/charts/nginx-ingress \
  --version 2.9.2 \
  --namespace nginx-ingress --create-namespace \
  --set controller.service.type=LoadBalancer \
  --set controller.allowEmptyIngressHost=true
```

Wait for the controller Service to receive an external address with `kubectl get service -n nginx-ingress`. The controller is configured to accept hostless Ingresses, so you can access the app through that address directly. Configure DNS and add a host to `k8s/ingress.yaml` if you want to use a custom domain. Hostless Ingresses do not support `spec.tls`; configure a default TLS secret on the controller if HTTPS is needed.

Configure GitHub repository variables:

| Variable | Value |
| --- | --- |
| `AWS_REGION` | AWS region containing ECR and EKS, such as `ap-south-1` |
| `ECR_REPOSITORY` | Existing ECR repository name |
| `EKS_CLUSTER_NAME` | Existing EKS cluster name |

Configure GitHub repository secrets (or production environment secrets) for AWS and the app:

| Secret | Value |
| --- | --- |
| `AWS_ACCESS_KEY_ID` | Access key ID for the IAM principal used by GitHub Actions |
| `AWS_SECRET_ACCESS_KEY` | Secret access key for that IAM principal |
| `GEMINI_API_KEY` | Gemini API key |

Give the IAM principal only the ECR login and image push permissions for the selected repository, `eks:DescribeCluster`, and Kubernetes access to apply resources in the cluster. Add the principal to the EKS cluster access entries (or equivalent Kubernetes authentication configuration) with permissions to manage the app namespace, deployments, services, config maps, secrets, and ingress resources. Use a dedicated deployment principal and rotate its keys regularly.

## Kubernetes resources

- `k8s/namespace.yaml` creates the namespace.
- `k8s/secrets.yaml.example` documents the Secret shape; do not apply it with placeholder values.
- `k8s/deployment.yaml` runs two non-root app replicas with health checks.
- `k8s/service.yaml` exposes the replicas inside the cluster.
- `k8s/ingress.yaml` routes traffic from the NGINX Ingress Controller to the service.

## Local Docker run

Build the image with `docker build -t ai-story-generator .`, then run it with the required environment values:

```sh
docker run --rm -p 8080:8080 \
  -e GEMINI_API_KEY="$GEMINI_API_KEY" \
  ai-story-generator
```

Open `http://localhost:8080`. The `/healthz` endpoint is used by Kubernetes probes.

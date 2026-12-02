# Windows 용 작업 모음 (make 대신)
# 사용: .\tasks.ps1 cluster
# 실행 정책 에러가 나면: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
param([Parameter(Mandatory)][string]$Task)

$ErrorActionPreference = "Stop"
$AppUrl = "https://raw.githubusercontent.com/GoogleCloudPlatform/microservices-demo/v0.10.7/release/kubernetes-manifests.yaml"

switch ($Task) {
    "cluster" {
        kind create cluster --config infra/kind.yaml
        kubectl get nodes
    }
    "app" {
        # TODO: boutique 네임스페이스 만들고 $AppUrl 적용, 모든 Pod 이 뜰 때까지 기다리기
        #   힌트: kubectl wait --for=condition=available deploy --all
        kubectl create namespace boutique --dry-run=client -o yaml | kubectl apply -f -
        kubectl apply -n boutique -f $AppUrl
        kubectl wait -n boutique --for=condition=available deploy --all --timeout=300s
    }
    "prometheus" {
        # TODO: helm repo add + helm upgrade --install (monitoring 네임스페이스, infra/prometheus-values.yaml)
        # TODO: kubectl apply -f infra/alerts.yaml
    }
    "loki" {
        # TODO: grafana 차트 저장소 추가, loki 와 alloy 설치
    }
    "port-forward" {
        # TODO: Prometheus 9090, Grafana 3000, Loki 3100, 쇼핑몰 8080
        #   힌트: 여러 개를 동시에 띄우려면 Start-Process 또는 터미널 여러 개
    }
    "down" {
        kind delete cluster --name oncall-demo
    }
    default { Write-Error "unknown task: $Task" }
}

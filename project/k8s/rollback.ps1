param(
    [Parameter(Mandatory=$true)][string]$Context,
    [Parameter(Mandatory=$true)][string]$ImageV1,
    [Parameter(Mandatory=$true)][string]$ImageV2
)
$ErrorActionPreference = 'Stop'
if ($Context -notmatch '^(docker-desktop|minikube|kind-.+)$') {
    throw 'Select a local Kubernetes context (docker-desktop, minikube or kind).'
}
function Invoke-LabKubectl {
    & kubectl --context $Context @args
    if ($LASTEXITCODE -ne 0) { throw "kubectl failed: $args" }
}
$manifest = (Get-Content "$PSScriptRoot/deployment.yaml" -Raw).Replace('IMAGE_V1', $ImageV1)
$manifest | & kubectl --context $Context apply -f -
if ($LASTEXITCODE -ne 0) { throw 'Apply failed' }
$probe = "import json,urllib.request; d=json.dumps({'sku':'SKU-A','quantity':2}).encode(); r=urllib.request.Request('http://127.0.0.1:8080/decision',data=d,headers={'Content-Type':'application/json'}); print(urllib.request.urlopen(r).read().decode())"
function Show-LabDecision {
    Invoke-LabKubectl rollout status deployment/uwb-orders --timeout=120s
    Invoke-LabKubectl exec deployment/uwb-orders '--' python -c $probe
}
Show-LabDecision
Invoke-LabKubectl set image deployment/uwb-orders "orders=$ImageV2"
Show-LabDecision
Invoke-LabKubectl rollout undo deployment/uwb-orders
Show-LabDecision
Invoke-LabKubectl rollout history deployment/uwb-orders

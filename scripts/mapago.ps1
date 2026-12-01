param(
    [ValidateSet('Start', 'Stop', 'Update')][string]$Action = 'Start',
    [ValidateRange(1, 65535)][int]$Port = 8765,
    [switch]$NoBrowser
)

$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$composeArgs = @('compose', '--project-name', 'mapago', '--project-directory', $repoRoot, '-f', (Join-Path $repoRoot 'compose.yaml'))
$lock = $null

function Invoke-Compose {
    param([string[]]$DockerArgs)
    & docker @composeArgs @DockerArgs
    if ($LASTEXITCODE -ne 0) {
        throw 'Docker Compose 작업에 실패했습니다. 위 오류를 확인하세요. 포트 충돌이면 MAPAGO_PORT를 변경하세요. 빌드 실패이면 인터넷 연결과 Docker 저장 공간을 확인하세요.'
    }
}

function Test-Engine {
    # Windows PowerShell은 네이티브 stderr도 ErrorActionPreference의 영향을 받는다.
    $ErrorActionPreference = 'Continue'
    & docker info --format '{{.OSType}}' *> $null
    return $LASTEXITCODE -eq 0
}

try {
    if ($env:MAPAGO_PORT -and -not $PSBoundParameters.ContainsKey('Port')) {
        $parsedPort = 0
        if (-not [int]::TryParse($env:MAPAGO_PORT, [ref]$parsedPort) -or $parsedPort -lt 1 -or $parsedPort -gt 65535) {
            throw 'MAPAGO_PORT는 1~65535 사이 숫자여야 합니다.'
        }
        $Port = $parsedPort
    }
    $env:MAPAGO_PORT = [string]$Port
    $url = "http://127.0.0.1:$Port"

    # PATH가 갱신되지 않은 설치 직후에도 일반적인 Desktop 설치 위치를 찾는다.
    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
        $desktopRoots = @(
            (Join-Path $env:ProgramFiles 'Docker\Docker'),
            (Join-Path $env:LOCALAPPDATA 'Programs\DockerDesktop')
        )
        foreach ($desktopRoot in $desktopRoots) {
            $dockerBin = Join-Path $desktopRoot 'resources\bin'
            if (Test-Path -LiteralPath (Join-Path $dockerBin 'docker.exe')) {
                $env:PATH = "$dockerBin;$env:PATH"
                break
            }
        }
    }
    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
        throw 'Docker Desktop이 없습니다. https://docs.docker.com/desktop/setup/install/windows-install/ 에서 설치한 뒤 다시 실행하세요.'
    }
    & docker compose version
    if ($LASTEXITCODE -ne 0) { throw 'Docker Compose를 사용할 수 없습니다. Docker Desktop을 업데이트하세요.' }

    # 한글 폴더에서도 같은 프로젝트를 사용하며 실행기 작업을 겹치지 않는다.
    $lock = New-Object System.Threading.Mutex($false, 'Local\Mapago-Launcher')
    try { $acquired = $lock.WaitOne(0) } catch [System.Threading.AbandonedMutexException] { $acquired = $true }
    if (-not $acquired) { throw '다른 마파고 실행기가 작업 중입니다. 완료 후 다시 실행하세요.' }

    if (-not (Test-Engine)) {
        if ($Action -eq 'Stop') {
            throw 'Docker 엔진이 꺼져 있거나 연결할 수 없습니다. Docker Desktop에서 상태를 확인하세요.'
        }
        Write-Host 'Docker Desktop을 시작합니다. 준비될 때까지 기다려 주세요.'
        $dockerExe = (Get-Command docker).Source
        $desktopExe = [IO.Path]::GetFullPath((Join-Path (Split-Path $dockerExe -Parent) '..\..\Docker Desktop.exe'))
        if (-not (Test-Path -LiteralPath $desktopExe)) {
            throw 'Docker Desktop을 자동으로 찾지 못했습니다. 시작 메뉴에서 Docker Desktop을 켜고 다시 실행하세요.'
        }
        Start-Process -FilePath $desktopExe -WindowStyle Hidden
        $deadline = (Get-Date).AddSeconds(180)
        while (-not (Test-Engine)) {
            if ((Get-Date) -gt $deadline) {
                throw 'Docker 준비 시간이 초과되었습니다. Docker Desktop의 WSL 2·가상화·Linux 컨테이너 설정을 확인한 뒤 다시 실행하세요.'
            }
            Start-Sleep -Seconds 2
        }
    }

    if ($Action -eq 'Stop') {
        Write-Host '마파고를 종료합니다. 진행 중인 대국은 사라집니다. Docker Desktop은 계속 실행됩니다.'
        Invoke-Compose -DockerArgs @('stop', 'mapago')
        Write-Host '마파고 종료 완료.'
    } else {
        if ($Action -eq 'Update') {
            Write-Host '현재 소스로 이미지를 갱신합니다. 진행 중인 대국은 사라질 수 있습니다.'
            Invoke-Compose -DockerArgs @('build', 'mapago')
        }
        # up은 실행 중인 컨테이너를 보존하며 이미지가 없을 때만 빌드한다.
        Write-Host "마파고 시작: $url (최초 빌드에는 시간이 걸릴 수 있습니다.)"
        Invoke-Compose -DockerArgs @('up', '-d', '--wait', '--wait-timeout', '90', 'mapago')
        $deadline = (Get-Date).AddSeconds(30)
        while ($true) {
            try {
                $response = Invoke-WebRequest -UseBasicParsing -Uri $url -TimeoutSec 3
                if ($response.StatusCode -eq 200 -and $response.Content.Contains('마파고')) { break }
            } catch { }
            if ((Get-Date) -gt $deadline) {
                throw '대국 화면 응답을 확인하지 못했습니다. Docker Desktop에서 mapago 로그를 확인하세요.'
            }
            Start-Sleep -Seconds 1
        }
        if (-not $NoBrowser) { Start-Process $url }
        Write-Host "대국 화면 준비 완료: $url"
    }
} catch {
    Write-Host "`n마파고 실행 오류: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
} finally {
    if ($lock) {
        if ($acquired) { $lock.ReleaseMutex() }
        $lock.Dispose()
    }
}

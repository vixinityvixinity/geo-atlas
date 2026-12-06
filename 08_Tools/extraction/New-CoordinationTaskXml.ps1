# Emits a Task Scheduler definition for review. It does not register a task.
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).ProviderPath
$manifest = Get-Content -LiteralPath (Join-Path $root 'MANIFEST.json') -Raw | ConvertFrom-Json
if ($root -ne $manifest.workspace) { throw 'Use the canonical TGeo workspace' }
$python = (Resolve-Path -LiteralPath (Join-Path $root '02_OCR/work/venv/Scripts/python.exe')).ProviderPath
$worker = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot 'coordination_service.py')).ProviderPath
$account = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$start = (Get-Date).AddMinutes(1).ToString("yyyy-MM-dd'T'HH:mm:ss")
$root = [Security.SecurityElement]::Escape($root)
$python = [Security.SecurityElement]::Escape($python)
$worker = [Security.SecurityElement]::Escape($worker)
@"
<Task version="1.4" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Description>TGeo Atlas bounded extraction coordination pass</Description>
  </RegistrationInfo>
  <Triggers>
    <LogonTrigger><Enabled>true</Enabled><UserId>$account</UserId></LogonTrigger>
    <TimeTrigger>
      <Repetition><Interval>PT5M</Interval><StopAtDurationEnd>false</StopAtDurationEnd></Repetition>
      <StartBoundary>$start</StartBoundary><Enabled>true</Enabled>
    </TimeTrigger>
  </Triggers>
  <Principals>
    <Principal id="LocalUser">
      <UserId>$account</UserId><LogonType>InteractiveToken</LogonType><RunLevel>LeastPrivilege</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <StartWhenAvailable>true</StartWhenAvailable>
    <Enabled>true</Enabled>
    <ExecutionTimeLimit>PT1H</ExecutionTimeLimit>
  </Settings>
  <Actions Context="LocalUser">
    <Exec>
      <Command>$python</Command><Arguments>-B -X utf8 "$worker" serve</Arguments>
      <WorkingDirectory>$root</WorkingDirectory>
    </Exec>
  </Actions>
</Task>
"@

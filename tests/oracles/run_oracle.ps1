param([string]$Requests,[string]$Output)
$ErrorActionPreference='Stop'
Add-Type -Path (Join-Path $PSScriptRoot 'CanUtilsOracle.cs')
$taskCases=Get-Content -LiteralPath $Requests -Raw -Encoding utf8 | ConvertFrom-Json
$taskResults=foreach($taskCase in $taskCases) {
 [CanUtilsOracle]::Length([uint32]$taskCase.can_id,[bool]$taskCase.extended,[string]$taskCase.data_hex)
}
ConvertTo-Json -InputObject @($taskResults) -Compress | Set-Content -LiteralPath $Output -Encoding utf8
Write-Output ('Oracle cases: '+$taskResults.Count)

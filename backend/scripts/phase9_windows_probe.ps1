# Use only with a disposable local test API. No speaker or file output.
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Speech
$api = "http://127.0.0.1:18000/api/v1"
$account = @{email="probe-$([guid]::NewGuid())@example.com"; password=[guid]::NewGuid().ToString("N")}
$token = (Invoke-RestMethod "$api/auth/register" -Method Post -ContentType application/json -Body ($account | ConvertTo-Json)).access_token
$headers = @{Authorization="Bearer $token"}
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    $text = "Riya, please do not take 15 milligrams of aspirin at noon."
    $payload = @{final_text=$text; language="en"; confirm=$true} | ConvertTo-Json
    foreach ($item in $synth.GetInstalledVoices()) {
        if (!$item.Enabled -or $item.VoiceInfo.Culture.TwoLetterISOLanguageName -ne "en") {continue}
        $synth.SelectVoice($item.VoiceInfo.Name)
        foreach ($trial in 1..3) {
            $stream = New-Object IO.MemoryStream
            $synth.SetOutputToWaveStream($stream)
            $timer = [Diagnostics.Stopwatch]::StartNew()
            $reply = Invoke-RestMethod "$api/speech/authored" -Headers $headers -Method Post -ContentType application/json -Body $payload
            if ($reply.confirmed_text -cne $text -or !$reply.fallback) {throw "Unexpected authorization"}
            $authMs = $timer.Elapsed.TotalMilliseconds
            $cpu = (Get-Process -Id $PID).TotalProcessorTime
            $timer.Restart()
            $synth.Speak([string]$reply.confirmed_text)
            $synth.SetOutputToNull()
            $ms = $timer.Elapsed.TotalMilliseconds
            $proc = Get-Process -Id $PID
            $bytes = $stream.ToArray()
            $stream.Dispose()
            $size = [BitConverter]::ToInt32($bytes,42)
            if ([Text.Encoding]::ASCII.GetString($bytes,0,4) -ne "RIFF" -or
                [Text.Encoding]::ASCII.GetString($bytes,8,8) -ne "WAVEfmt " -or
                [Text.Encoding]::ASCII.GetString($bytes,38,4) -ne "data" -or
                [BitConverter]::ToInt32($bytes,4)+8 -ne $bytes.Length -or
                [BitConverter]::ToInt32($bytes,20) -ne 65537 -or
                [BitConverter]::ToInt32($bytes,24) -ne 22050 -or
                [BitConverter]::ToInt16($bytes,34) -ne 16 -or
                $size -le 0 -or $size%2 -or $size+46 -ne $bytes.Length -or
                [Convert]::ToBase64String($bytes,46,$size) -notmatch "[B-Za-z0-9+/]") {throw "Invalid WAV"}
            [pscustomobject]@{voice=$synth.Voice.Name; trial=$trial; authMs=[math]::Round($authMs,1)
                synthesisMs=[math]::Round($ms,1); cpuMs=($proc.TotalProcessorTime-$cpu).TotalMilliseconds
                peakHostMiB=[math]::Round($proc.PeakWorkingSet64/1MB,1); seconds=[math]::Round($size/44100,3)
                rtf=[math]::Round($ms*44.1/$size,4); bytes=$bytes.Length}
        }
    }
} finally {
    $synth.Dispose()
    Invoke-RestMethod "$api/account/data" -Headers $headers -Method Delete | Out-Null
}

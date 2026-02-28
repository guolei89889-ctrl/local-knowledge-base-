$pptPath = 'j:\转存\锤子手机\新建文件夹\1_国家法官学院 建工合同 课件 6.26.ppt'
$pptxPath = $pptPath + 'x'

if (Test-Path $pptPath) {
    Write-Host "Found: $pptPath"
    $size = (Get-Item $pptPath).Length / 1MB
    Write-Host "Size: $([math]::Round($size, 2)) MB"

    try {
        $powerpoint = New-Object -ComObject PowerPoint.Application
        $powerpoint.Visible = $false

        $deck = $powerpoint.Presentations.Open($pptPath)
        $deck.SaveAs($pptxPath, 24)
        $deck.Close()
        $powerpoint.Quit()

        Write-Host "Converted to: $pptxPath" -ForegroundColor Green

        [System.Runtime.Interopservices.Marshal]::ReleaseComObject($deck) | Out-Null
        [System.Runtime.Interopservices.Marshal]::ReleaseComObject($powerpoint) | Out-Null
        [GC]::Collect()
        [GC]::WaitForPendingFinalizers()
    }
    catch {
        Write-Host "Error: $_" -ForegroundColor Red
    }
} else {
    Write-Host "File not found!" -ForegroundColor Red
}

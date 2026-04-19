# ============================================================================
# PNEUMONIA DETECTION: APP LAUNCHER
# Choose between Basic and Enhanced versions
# ============================================================================

Write-Host "╔════════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║   🫁 PNEUMONIA DETECTION WEB APP - LAUNCHER                  ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host ""

Write-Host "Choose which version to run:" -ForegroundColor Yellow
Write-Host "  1) 🌐 BASIC VERSION - Simple image upload & analysis" -ForegroundColor Green
Write-Host "     • Single image upload"
Write-Host "     • Anomaly score calculation"
Write-Host "     • Risk classification"
Write-Host ""
Write-Host "  2) 🔐 ENHANCED VERSION - Professional with authentication" -ForegroundColor Magenta
Write-Host "     • User login & account creation"
Write-Host "     • Analysis history tracking"
Write-Host "     • User dashboard with statistics"
Write-Host "     • Dark theme with professional UI"
Write-Host "     • Multiple detailed features"
Write-Host ""

$choice = Read-Host "Enter your choice (1 or 2)"

if ($choice -eq "1") {
    Write-Host ""
    Write-Host "🚀 Launching BASIC VERSION..." -ForegroundColor Green
    Write-Host "📍 URL: http://localhost:8501" -ForegroundColor Cyan
    Write-Host ""
    
    & "c:\Users\satya sai\OneDrive\Desktop\pnenumonia detection\.venv-1\Scripts\streamlit.exe" run streamlit_app.py
}
elseif ($choice -eq "2") {
    Write-Host ""
    Write-Host "🚀 Launching ENHANCED VERSION..." -ForegroundColor Magenta
    Write-Host "📍 URL: http://localhost:8501" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Default Test Account:" -ForegroundColor Yellow
    Write-Host "  Email: demo@example.com" -ForegroundColor White
    Write-Host "  Password: demo123" -ForegroundColor White
    Write-Host ""
    Write-Host "Or create your own account! ✨" -ForegroundColor Cyan
    Write-Host ""
    
    & "c:\Users\satya sai\OneDrive\Desktop\pnenumonia detection\.venv-1\Scripts\streamlit.exe" run streamlit_app_enhanced.py
}
else {
    Write-Host "❌ Invalid choice. Please enter 1 or 2" -ForegroundColor Red
    exit 1
}

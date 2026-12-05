# Record a terminal demo with vhs (https://github.com/charmbracelet/vhs):
#   vhs docs/demo.tape
Output docs/demo.gif
Set FontSize 16
Set Width 1200
Set Height 720
Set Theme "Catppuccin Mocha"

Type "rules-archaeologist demo --limit 6"
Sleep 400ms
Enter
Sleep 3s
Type "rules-archaeologist demo --out-dir dig-report -q && open dig-report/report.html"
Sleep 400ms
Enter
Sleep 3s

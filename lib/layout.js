// Panels only: desktop wallpapers and widgets remain untouched. The MODE parameter is set by install.sh
panels().forEach(function (p) { p.remove(); });

function panel(align, fit, height) {
    var p = new Panel;
    p.location = "bottom";
    p.height = height;
    p.floating = true;
    p.alignment = align;
    p.lengthMode = fit ? "fit" : "fill";
    return p;
}

if (MODE === "islands") {
    var dock = panel("center", true, 52);
    dock.addWidget("org.kde.plasma.kickoff");
    dock.addWidget("org.kde.plasma.icontasks");
    // Don't let the Doc get behind the right-hand island.
    dock.maximumLength = Math.max(480, screenGeometry(dock.screen).width - 760);

    var status = panel("right", true, 52);
    status.addWidget("org.kde.plasma.systemtray");
    status.addWidget("org.kde.plasma.digitalclock");
} else {
    var bar = panel("center", false, 48);
    bar.addWidget("org.kde.plasma.kickoff");
    bar.addWidget("org.kde.plasma.icontasks");
    bar.addWidget("org.kde.plasma.marginsseparator");
    bar.addWidget("org.kde.plasma.systemtray");
    bar.addWidget("org.kde.plasma.digitalclock");
    bar.addWidget("org.kde.plasma.showdesktop");
}

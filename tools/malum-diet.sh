#!/bin/sh
# malum-diet.sh apply|undo : turn background services off (or back on) with launchctl overrides. Only what "apply" changed is undone. Restart afterwards.
# Kept on purpose: login, keychain, privacy (tccd), XProtect, networking, screen sharing (incl. replayd), Dock, Finder, Control Centre, contacts and calendars.
D="/Library/Application Support/Malum"; S="$D/diet-changed.txt"; U=501
SYS="modelcatalogd modelmanagerd nearbyd cloudd corespeechd_system icloud.findmydeviced findmymacd findmy.findmybeaconingd AirPlayXPCHelper triald.system gamepolicyd GameController.gamecontrollerd nfcd seld aned aneuserd rtcreportingd wifianalyticsd audioanalyticsd cloudtelemetryd AssetCache.builtin AssetCacheManagerService AssetCacheTetheratorService AssetCacheLocatorService uarpassetmanagerd uarpd accessoryupdaterd backupd-helper PerfPowerServices PerfPowerTelemetryClientRegistrationService SubmitDiagInfo corerepaird"
USR="campo CampoRemoteService assistantd assistant_cdmd siriknowledged siri.context.service sirittsd corespeechd speechmaintenanced generativeexperiencesd GenerativeFunctions.agentstored ModelCatalogAgent textunderstandingd suggestd knowledge-agent BiomeAgent triald photolibraryd photoanalysisd mediaanalysisd cloudd bird syncdefaultsd homed studentd assessmentagent identityservicesd telephonyutilities.callservicesd CommCenter CallHistoryPluginHelper cmfsyncagent StatusKitAgent sociallayerd stickersd contacts.donation-agent sharingd cmio.ContinuityCaptureAgent replicatord AirPlayUIAgent icloud.searchpartyuseragent findmy.findmylocateagent icloud.findmydeviced.findmydevice-user-agent routined CoreRoutine.helperservice milod BTServer.cloudpairing GameController.gamecontrolleragentd familycircled askpermissiond FamilyControlsAgent ScreenTimeSettingsAgent UsageTrackingAgent AppSSOAgent SoftwareUpdateNotificationManager AMPDeviceDiscoveryAgent amsengagementd accessibility.heard inputanalyticsd diagnostics_agent intelligentroutingd spotlightknowledged.updater hybridsearchd chronod"
[ "$(id -u)" = 0 ] || { echo "run with sudo"; exit 1; }
case "$1" in
apply)
  touch "$S"; n=0
  for p in system gui/$U; do
    off=$(launchctl print-disabled $p); [ $p = system ] && L=$SYS || L=$USR
    for l in $L; do l=com.apple.$l; echo "$off" | grep -E "\"$l\" => (disabled|true)" >/dev/null && continue
      launchctl disable $p/$l && { grep -qx "$p/$l" "$S" || echo "$p/$l" >> "$S"; n=$((n+1)); }; done; done
  if mdutil -s / | grep -q "Indexing enabled"; then mdutil -a -i off >/dev/null 2>&1; grep -qx spotlight "$S" || echo spotlight >> "$S"; fi
  echo "$n services switched off, Spotlight indexing off. Restart to apply. Undo: $0 undo";;
undo)
  while read -r t; do [ "$t" = spotlight ] && mdutil -a -i on >/dev/null 2>&1 || launchctl enable "$t"; done < "$S"; mv "$S" "$S.undone"; echo "all back on after a restart";;
*) echo "usage: $0 apply|undo"; exit 2;;
esac

# Project Malum without a Mac

[Project Malum](https://github.com/Cam396/ProjectMalum) runs macOS 27 on a Raspberry Pi 5. Its installer needs an
Apple silicon Mac to build the disk image. This guide and its scripts build the same image on an ordinary
**Intel or AMD PC with Linux**, then write it to an SD card.

This is unofficial and experimental. Please don't report problems with it to Project Malum unless they also happen
with an image built the official way.

> **Apple's licence:** Apple only allows macOS on Apple hardware. That covers the Raspberry Pi and also the small
> Intel macOS Recovery VM used here. Read the licence and the law where you live, and decide for yourself. This repository contains none
> of Apple's files; the scripts download them from Apple.

## How it works

Most of Malum's build is ordinary code that also runs on Linux. Only creating and filling the APFS volumes needs macOS.

1. A container builds the Pi kernel, the drivers and a few helper programs.
2. The macOS 27.2.1 images are downloaded from Apple, decrypted and checked against Malum's checksums.
3. **Intel macOS 26 Recovery** starts in a virtual machine, without network access, and makes the APFS volumes. No macOS is
   installed for this, and no Apple account is needed.
4. The result is one image file, which Malum's own installer can write to a card from Linux.

## What was tested

| | |
|---|---|
| PC | AMD Ryzen laptop, Fedora 44 |
| Pi | Raspberry Pi 5 with **4 GB** (newer "D0" chip), 128 GB SD card |
| Malum | commit `2d48988`, macOS 27.2.1 (`26B131`) |
| Works | macOS starts and reaches the desktop; USB keyboard and mouse, Ethernet, Wi-Fi, SSH |
| Trouble | HDMI picture, see [below](#no-picture-or-a-picture-in-the-corner); Screen Sharing stayed black |
| Not tested | An 8 GB Pi, which is the only size Malum supports; Intel PCs; other Linux distributions |

## What you need

- A 64-bit Intel or AMD PC with Linux, virtualization turned on in the BIOS (`/dev/kvm` exists), and 16 GB of memory.
- `podman`, `git`, `curl` and Python 3.
- About **60 GB of free space**, and about **16 GB of downloads**. Avoid mobile data.
- A **Raspberry Pi 5**. A Pi 4 or older can't run this. 8 GB is what Malum supports; 4 GB works with an
  [extra step](#pi-with-4-gb), slowly.
- The official 27 W power supply, a monitor, a USB keyboard and mouse.
- A good SD card of 32 GB or more, and a reliable card reader. **The card gets erased.**

On Fedora: `sudo dnf install podman git curl python3`. On Debian or Ubuntu: `sudo apt install podman git curl python3`.
If `/dev/kvm` isn't usable, run `sudo usermod -aG kvm $USER` and log in again.

## 1. Build the image

```bash
git clone https://github.com/Wynplusplus/Project_malum_no_mac
cd Project_malum_no_mac
./build.sh --account yourname --hostname malum --timezone Europe/London
```

It asks for a password for the new macOS account. Choose a good one now: the usual ways to change it failed on the Pi.

Useful options (`ProjectMalum/malum-install --help` lists more):

- `--ssh-key /p/id_ed25519.pub` turns on SSH. **Recommended:** it is often the only way in while the picture isn't
  working. Copy your public key into this folder first, because the build only sees this folder, as `/p`.
- `--password-file /p/password.txt` reads the password from a file instead of asking. Delete the file afterwards.

The download takes the longest and continues where it stopped if you run the command again. After that the build took
about 4 minutes. You get `malum-base.img`, which contains your account, so don't share it.

## 2. Write the card

Find the card, and check its name and size **carefully**:

```bash
ProjectMalum/malum-install list-drives
```

Then write it, with your card's name in place of `sdX`:

```bash
sudo ProjectMalum/malum-install --base-image "$PWD/malum-base.img" --boot-from-base --disk sdX
```

This erases the card and asks you to confirm.

*Tested differently:* I composed the image with the same command, using `--out card.img --size ...` in place of `--disk`, and wrote
that file with my own script, which read everything back to compare. The direct `--disk` way above is Malum's own and wasn't tried here.

**Don't trust a cheap card reader.** Mine returned wrong data without any error. If something odd
happens, read the card back and compare, or try another reader.

## Pi with 4 GB

Do this **before the first start**. The normal kernel tells macOS it has 7 GB. On my 4 GB Pi that crashed about 15 seconds into
every start. Build a kernel for 3 GB:

```bash
./kernel-variant.sh --mem-gb 3
```

Mount the card's first partition, `BOOT` (most desktops do this when you open it), and copy the kernel to it:

```bash
B=/run/media/$USER/BOOT          # wherever yours is mounted
cp kernel_variant.img "$B/"
sed -i 's/^kernel=.*/kernel=kernel_variant.img/' "$B/config.txt"
sync; umount "$B"
```

The original kernel stays on the card. To go back, change that line to `kernel=kernel_2712.img`.

## 3. First start

1. Put the card in the Pi. Connect the monitor to the HDMI port **nearest the USB-C power socket**, then turn on the monitor and the Pi.
2. **Wait at least 20 minutes** before you decide it failed. Don't cut the power while it works.
3. Log in. The first login is very slow. If it says your password has expired, choose **Continue**.
4. In Setup Assistant, **don't sign in to an Apple account**; that step failed here. Choose
   *Other Sign-In Options* and skip it. Don't force the assistant to close, because that logs you out.

**Don't install macOS updates.** They replace files Malum needs.

To shut down without a picture, hold the Pi's power button for about 2½ seconds, let go, and press Enter.

## Problems

### Is it running at all?

| Sign | Meaning |
|---|---|
| Caps Lock light on the keyboard reacts | macOS is running; only the picture is missing |
| Green light flickers now and then | macOS is using the card |
| Green light steady for 20 minutes | Probably crashed or never started |
| No boot screen even without a card | Check the monitor, cable and power first |

With SSH on, connect the Pi to your router, or straight to the PC with a network cable (set that
connection to *link-local only*), and try `ssh yourname@malum.local`.

### No picture, or a picture in the corner

macOS switches the monitor to another mode while it starts. On an ultrawide monitor that ended in "no signal".
This kernel keeps the picture the Pi starts with, at 1920x1080:

```bash
./kernel-variant.sh --res 1920x1080 --always-connected     # add --mem-gb 3 on a 4 GB Pi
```

Copy it to the card as [above](#pi-with-4-gb), and set the same size in `config.txt`:

```bash
sed -i 's/^framebuffer_width=.*/framebuffer_width=1920/; s/^framebuffer_height=.*/framebuffer_height=1080/' "$B/config.txt"
```

If the sizes don't match, the picture sits in a corner and clicks land in the wrong place.
With `--always-connected`, macOS also draws its desktop when no monitor is found. Here, macOS then drew a correct 1920x1080 desktop,
which I saw over the network; I haven't confirmed this kernel on an HDMI monitor.

### Screen Sharing is black

Turning it on over SSH isn't enough. macOS wants the switch in *System Settings → General → Sharing* turned off and on
at the Pi itself. I couldn't confirm that this fixes it.

### It's slow, or memory is full

[`tools/malum-diet.sh`](tools/malum-diet.sh) switches off about 95 background services and Spotlight indexing. Copy it to the Pi and run:

```bash
sudo sh malum-diet.sh apply      # then restart; "undo" brings everything back
```

On the 4 GB Pi this cut the running processes from about 415 to 215. Siri, iCloud, Find My, AirDrop, Messages, FaceTime, Photos,
Home, Screen Time, AirPlay, widgets and file search stop working. It expects your account to be the first one (user ID 501).

### The build fails

- **"no boot menu", "no Recovery" or "no shell":** the VM was too slow or missed a key. Run `build.sh` again. The VM's last screen is in `vm/screen.ppm`.
- **A patch or version error:** the scripts are tied to one version of Malum. Delete the `ProjectMalum` folder and try again.
- **`doctor` reports a missing kernel:** harmless here, because `--boot-from-base` uses the one in the image.

## Security

Malum turns off much of macOS's protection. Don't keep anything important on the Pi, use a strong password, and
think twice before using it on a network you share.

## Clean up

When the Pi works, delete `rootfs`, `cache`, `vm/BaseSystem.img` and the images to get the space back.
Keep them if you may want another kernel or a rebuild.

## Credits

- [Project Malum](https://github.com/Cam396/ProjectMalum) by cam396 and contributors (MIT) does all the hard work.
- [OSX-KVM](https://github.com/kholia/OSX-KVM) starts macOS Recovery in the VM.
- [python-build-standalone](https://github.com/astral-sh/python-build-standalone) provides Python inside Recovery.

The scripts were written with Claude Code. MIT licence, see [LICENSE](LICENSE).

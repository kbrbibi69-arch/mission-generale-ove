#!/usr/bin/env bash
# Version CA : même modèle de mixage que la V5 — voix −16 LUFS (légère présence +2 dB à 3,2 kHz), musique −31 LUFS ;
# habillage sonore discret −36 LUFS.
set -euo pipefail
cd "$(dirname "$0")/../../.."
ffmpeg -hide_banner -loglevel error -y -i assets/audio/voix-off-ca.wav \
  -af "highpass=f=70,equalizer=f=3200:t=q:w=1.1:g=2,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120,loudnorm=I=-16:TP=-1.5:LRA=9" \
  -ar 44100 -ac 1 .media/vo-ca.wav
mv .media/vo-ca.wav assets/audio/voix-off-ca.wav
ffmpeg -hide_banner -loglevel error -y -i .media/music-raw-ca.wav \
  -af "lowpass=f=5200,highpass=f=40,loudnorm=I=-31:TP=-6:LRA=11" -ar 44100 -b:a 192k assets/audio/musique-ca.mp3
ffmpeg -hide_banner -loglevel error -y -i .media/habillage-raw-ca.wav \
  -af "loudnorm=I=-36:TP=-8:LRA=11" -ar 44100 assets/audio/habillage-ca.wav

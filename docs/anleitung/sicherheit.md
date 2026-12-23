**Anleitung:** [Übersicht](README.md) · [Einrichtung](einrichtung.md) · [FreeCAD](freecad.md) · [SolidCraft](solidcraft.md) ·
[PythonSCAD](pythonscad.md) · [OpenSCAD](openscad.md) · [Onshape](onshape.md) · [FEM](fem.md) · [Aufgaben](aufgaben.md) ·
Sicherheit · [Lehrkräfte](lehrkraefte.md) · [English](en/sicherheit.md)

# Sicherheit

Code von einer KI ist ein Programm, und Programme können mehr als Körper bauen. NIT-CAD behandelt die fünf Reiter
deshalb unterschiedlich: je nachdem, was ihr Code auf dem Rechner anrichten könnte.

| Reiter | Was der Code kann | Was NIT-CAD tut |
|---|---|---|
| FreeCAD, PythonSCAD | echtes Python: Dateien lesen/löschen, Programme starten, ins Internet | Code aus Chat oder Browser läuft erst nach Freigabe; Prüfung auf auffällige Befehle |
| SolidCraft | Konstruktionsbefehle, dazu Datei- und Programmbefehle | Datei- und Programmbefehle sind gesperrt |
| OpenSCAD | nur Geometrie | rechnet sofort |
| Onshape | läuft auf dem Onshape-Server, kostet API-Aufrufe | sendet nur nach Klick auf ▶ Berechnen |

## Die gelbe und die rote Leiste

Kommt FreeCAD- oder PythonSCAD-Code aus dem Chat oder dem Browser, wird er noch **nicht** ausgeführt. Über dem
Code erscheint eine **gelbe Leiste**. Erst ein Klick auf **▶ Ausführen** (oder F5) rechnet ihn. Danach dürfen die
Schieberegler frei rechnen, bis wieder neuer Code von außen kommt.

Vorher prüft NIT-CAD den Code auf Befehle, die eine Konstruktion nicht braucht:

- `import os`, `sys`, `subprocess`, `shutil`, `socket` …
- Dateien öffnen, schreiben, löschen (`open(`, `remove`, `rmtree` …)
- Programme starten (`system`, `Popen` …)
- `eval`, `exec`, `__import__`, versteckte Zugriffe über `getattr` oder `__…__`
- Internetzugriffe, Base64-Tricks
- Speichern und Exportieren auf eigene Faust, `FreeCADGui`
- PythonSCAD-Befehle, die Code oder Dateien von außen laden (`nimport`, `osimport`, `osinclude`, `osuse`, `scad`)

Findet NIT-CAD so etwas, wird die Leiste **rot**. Sie nennt die Zeilen, und die Zeilen werden im Code markiert.
Wer trotzdem ausführt, muss das noch einmal bestätigen.

![Rote Prüfleiste mit verdächtigen Zeilen](../../app/anleitung/img/sicherheit_rot.png?v=1.4.0)

> **Ehrlich gesagt:** Die Prüfung ist eine Hilfe, keine Sandbox. Wer es darauf anlegt, kann Python-Code so
> verschleiern, dass keine Regel anschlägt. Der eigentliche Schutz ist, dass ein Mensch den Code ansieht und
> freigibt. Im Unterricht lohnt es sich, kurz darüber zu sprechen: Warum führt man fremden Code nicht ungelesen
> aus?

## Einstellungen für Lehrkräfte

Unter **⚙ Optionen → Sicherheit** (ab Werk ist beides aus):

- **Python-Code aus Chat und Browser automatisch ausführen**: nur, wenn die Prüfung nichts findet. Bequem für
  Kurse, die verstehen, was sie tun.
- **SolidCraft: Datei- und Programmbefehle erlauben**: z. B. für einen Informatikkurs, der mit
  SolidCraft-Befehlen selbst Dateien schreiben soll.

**Empfehlung: beide Kästchen leer lassen.** PythonSCAD- und FreeCAD-Skripte sind echtes Python. Sie dürfen auf dem
Rechner alles, was das angemeldete Konto darf: Dateien löschen, Programme starten, Daten ins Internet schicken. Eine
KI kann sich irren, und ein eingefügter Text oder eine Webseite kann ihr schädlichen Code unterschieben. Der Klick
auf **▶ Ausführen** gibt den Lernenden einen Moment zum Hinschauen, und die Prüfung markiert auffällige Befehle
rot. Die SolidCraft-Datei-Befehle braucht eine Konstruktion nie, denn Speichern und Exportieren erledigt NIT-CAD
selbst. Das Fenster ⚙ Optionen erklärt das auch direkt in NIT-CAD.

## Onshape-Schlüssel

- Die Schlüssel liegen geschützt auf dem Rechner: unter Windows verschlüsselt, unter macOS und Linux im
  Schlüsselbund.
- Die Anmeldung wird nur an `onshape.com` geschickt, auch bei Weiterleitungen.
- Schlüssel nie in den Chat kopieren. NIT-CAD fragt nie im Chat danach.

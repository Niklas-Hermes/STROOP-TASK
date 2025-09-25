from psychopy import visual, core, event, gui, data, monitors
import random
import pandas as pd
import os

# === Einstellungen ===
colors = ["red", "green", "yellow", "blue"]
color_keys = {"red": "r", "green": "g", "yellow": "y", "blue": "b"}
phases = ["Pre", "Post1", "Post2"]

# === Teilnehmer-Code abfragen ===
dlg = gui.Dlg(title="Stroop Test")
dlg.addField("VP-Code:")
ok_data = dlg.show()
if dlg.OK and ok_data is not None:
    vp_code = ok_data[0]
else:
    core.quit()

# === Fenster erstellen (ca. 3/4 Bildschirmgröße) ===
try:
    mon = monitors.Monitor('testMonitor')
    screen_width, screen_height = mon.getSizePix()
    window_size = [int(screen_width * 0.75), int(screen_height * 0.75)]
except:
    window_size = [1200, 800]  # Fallback
win = visual.Window(size=window_size, fullscr=False, color="white", units="height")

# === TextStim für Instruktionen & Pausen (klein) ===
text_stim_small = visual.TextStim(win, text="", color="black", height=0.03, wrapWidth=1.3)

# === TextStim für Testwörter (groß) ===
text_stim_large = visual.TextStim(win, text="", color="black", height=0.09)

# === Instruktionen ===
instructions = (
    "Sie sehen nun die Wörter 'RED', 'YELLOW', 'GREEN', 'BLUE' auf dem Bildschirm.\n"
    "Geben Sie als Antwort schnellstmöglich die **Farbe** an, in der das Wort geschrieben ist – NICHT die Bedeutung des Wortes.\n"
    "\nTastenzuordnung:\nRED = r\nGREEN = g\nYELLOW = y\nBLUE = b"
    "\n\n[Drücken Sie eine beliebige Taste, um zu starten.]"
)

def show_instructions():
    text_stim_small.text = instructions
    text_stim_small.color = "black"
    text_stim_small.draw()
    win.flip()
    event.waitKeys()

# === Zusätzliche Info vor Übungsdurchgang ===
info_text = (
    "Es folgen nun 10 Testdurchgänge, in denen Ihnen \"richtig\" oder \"falsch\" angezeigt wird.\n"
    "Bei den Durchgängen danach erhalten Sie keine Rückmeldung mehr."
)

def show_info_text():
    text_stim_small.text = info_text
    text_stim_small.color = "black"
    text_stim_small.draw()
    win.flip()
    event.waitKeys()

# === Trials erzeugen ===
def generate_trials(n_congruent, n_incongruent):
    trials = []
    for _ in range(n_congruent):
        color = word = random.choice(colors)
        trials.append({"word": word.upper(), "color": color, "congruent": 1})
    for _ in range(n_incongruent):
        word, color = random.sample(colors, 2)
        trials.append({"word": word.upper(), "color": color, "congruent": 0})

    max_attempts = 1000
    attempts = 0
    while attempts < max_attempts:
        random.shuffle(trials)
        # Prüfen, ob zwei identische Trials hintereinander sind
        has_duplicate = False
        for i in range(len(trials) - 1):
            if (trials[i]['word'] == trials[i+1]['word'] and
                trials[i]['color'] == trials[i+1]['color']):
                has_duplicate = True
                break
        if not has_duplicate:
            break
        attempts += 1
    else:
        print("Warnung: Konnte keine Folge ohne identische aufeinanderfolgende Trials finden.")

    return trials

# === Trial ausführen ===
def run_trials(trials, phase, feedback=False):
    data = []
    for i, trial in enumerate(trials):
        text_stim_large.text = trial["word"]
        text_stim_large.color = trial["color"]
        text_stim_large.draw()
        win.flip()
        clock = core.Clock()
        keys = event.waitKeys(keyList=list(color_keys.values()), timeStamped=clock)

        if keys:
            key, rt = keys[0]
            rt_ms = int(rt * 1000)
            correct_color = trial["color"]
            correct_key = color_keys[correct_color]
            correct = int(key == correct_key)
        else:
            rt_ms = -1
            correct = 0
            key = "none"

        if feedback:
            fb_text = "Richtig" if correct else "Falsch"
            text_stim_small.text = fb_text
            text_stim_small.color = "black"
            text_stim_small.draw()
            win.flip()
            core.wait(1.0)

        data.append({
            "VP": vp_code,
            "Phase": phase,
            "Trial": i + 1,
            "Word": trial["word"],
            "Color": trial["color"],
            "Key": key,
            "RT_ms": rt_ms,
            "Correct": correct,
            "Congruent": trial["congruent"]
        })
    return data

# === Pausenbildschirm ===
def pause_screen():
    text_stim_small.text = "Pause – Wenden Sie sich bitte an den Versuchsleiter.\n\n[Drücken Sie eine Taste, um fortzufahren.]"
    text_stim_small.color = "black"
    text_stim_small.draw()
    win.flip()
    event.waitKeys()

# === Ablauf ===
all_data = []

show_instructions()
show_info_text()

# Übungsdurchgang mit Feedback (10 Trials)
practice_trials = generate_trials(5, 5)
all_data += run_trials(practice_trials, phase="Practice", feedback=True)

pause_screen()
show_instructions()

# Hauptphasen mit je 30 Trials
for phase in phases:
    main_trials = generate_trials(6, 24)
    all_data += run_trials(main_trials, phase=phase)
    pause_screen()
    show_instructions()

# === Ende ===
text_stim_small.text = "Test abgeschlossen. Vielen Dank!"
text_stim_small.color = "black"
text_stim_small.draw()
win.flip()
core.wait(3)
win.close()

# === Daten speichern ===
data_folder = "stroop_data"
os.makedirs(data_folder, exist_ok=True)
filename_base = os.path.join(data_folder, f"stroop_{vp_code}")

df = pd.DataFrame(all_data)
df.to_csv(filename_base + ".csv", index=False, sep=";")

with open(filename_base + ".txt", "w") as f:
    f.write("VP;Phase;Trial;Word;Color;Key;RT_ms;Correct;Congruent\n")
    for row in all_data:
        f.write(";".join(str(row[k]) for k in ["VP", "Phase", "Trial", "Word", "Color", "Key", "RT_ms", "Correct", "Congruent"]) + "\n")

# === Mittelwerte berechnen ===
def berechne_mittel(df, phase_label):
    d = df[df['Phase'] == phase_label]
    mittel = {
        f'{phase_label}_Correct_Mean': d['Correct'].mean(),
        f'{phase_label}_RT_Mean': d[d['RT_ms'] > 0]['RT_ms'].mean(),
        f'{phase_label}_RT_Correct_Mean': d[(d['Correct'] == 1) & (d['RT_ms'] > 0)]['RT_ms'].mean(),
        f'{phase_label}_Congruent_Correct_Mean': d[d['Congruent'] == 1]['Correct'].mean(),
        f'{phase_label}_Incongruent_Correct_Mean': d[d['Congruent'] == 0]['Correct'].mean(),
        f'{phase_label}_Congruent_RT_Mean': d[(d['Congruent'] == 1) & (d['RT_ms'] > 0)]['RT_ms'].mean(),
        f'{phase_label}_Incongruent_RT_Mean': d[(d['Congruent'] == 0) & (d['RT_ms'] > 0)]['RT_ms'].mean()
    }
    return mittel

mittel_pre = berechne_mittel(df, "Pre")
mittel_post1 = berechne_mittel(df, "Post1")
mittel_post2 = berechne_mittel(df, "Post2")

mittel_df = pd.DataFrame([{**mittel_pre, **mittel_post1, **mittel_post2}])
mittel_df.to_excel(filename_base + "_mittelwerte.xlsx", index=False)

# === Rohdaten "wide" in 2 Zeilen exportieren (nur Pre, Post1, Post2, Trials 1-90, ohne Practice) ===
def export_raw_wide(df, filename):
    cols_to_wide = ['Word', 'Color', 'Key', 'RT_ms', 'Correct', 'Congruent']
    # Filter: nur Pre, Post1, Post2, Trials 1-90 (also exclude Practice and Trials >90)
    df_filtered = df[(df['Phase'].isin(phases)) & (df['Trial'] <= 90)]
    wide_data = {}
    for col in cols_to_wide:
        for trial_num, val in enumerate(df_filtered[col], start=1):
            wide_data[f"{col}_{trial_num}"] = [val]
    wide_df = pd.DataFrame(wide_data)
    wide_df.insert(0, "VP", df['VP'].iloc[0])
    wide_df.to_excel(filename, index=False)

filename_raw_wide = filename_base + "_alle_versuche_wide.xlsx"
export_raw_wide(df, filename_raw_wide)

print(f"✅ Daten gespeichert unter:\n- {filename_base}.csv\n- {filename_base}.txt\n- {filename_base}_mittelwerte.xlsx\n- {filename_raw_wide}")

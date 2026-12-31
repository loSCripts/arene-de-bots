package fr.fanal.app;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.media.AudioAttributes;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.speech.tts.Voice;
import android.util.Log;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** La voix de Fanal et son oreille : celles que le téléphone a déjà. Tout se passe sur le fil principal, comme Android le demande. */
final class Voix implements RecognitionListener {
    private static final int PREPARE = 0, PRETE = 1, ABSENTE = -1;
    private static final long VITE = 700;

    private final Activity e;
    private final Handler h = new Handler(Looper.getMainLooper());
    private final List<String[]> attente = new ArrayList<>();
    private final Runnable demarrer = this::demarrer;
    private TextToSpeech parole;
    private volatile int etat = PREPARE;
    private String voix = "", dernier = "";
    private float vitesse = 1;
    private SpeechRecognizer oreille;
    private volatile boolean ecoute;
    private int reprises;
    private long depart, volume;

    Voix(Activity e) { this.e = e; parole = new TextToSpeech(e.getApplicationContext(), x -> h.post(() -> prete(x))); }

    // ---------- Parler ----------

    /** Faux seulement quand on est sûr qu'aucune voix française n'est installée. */
    boolean parle() { return etat != ABSENTE; }

    private void prete(int x) {
        if (parole == null) return;
        boolean ok = x == TextToSpeech.SUCCESS && parole.setLanguage(Locale.FRANCE) >= TextToSpeech.LANG_AVAILABLE;
        etat = ok ? PRETE : ABSENTE;
        if (ok) {
            parole.setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build());
            parole.setOnUtteranceProgressListener(new UtteranceProgressListener() {
                @Override public void onStart(String id) {}
                @Override public void onDone(String id) { Ecran.dire("dit", id); }
                @Override public void onError(String id) { Ecran.dire("dit", id); }
                @Override public void onStop(String id, boolean coupee) { Ecran.dire("dit", id); }
            });
        } else Log.w("Fanal", "Pas de voix française (" + x + ")");
        for (String[] a : attente) dire(a[0], a[1]);
        attente.clear();
        Ecran.dire("etat", null);
    }

    void dire(String id, String texte) {
        if (etat == PREPARE) { attente.add(new String[] {id, texte}); return; }
        if (etat == ABSENTE) { Ecran.dire("dit", id); return; }
        regler();
        int max = TextToSpeech.getMaxSpeechInputLength() - 1;
        if (parole.speak(texte.length() > max ? texte.substring(0, max) : texte, TextToSpeech.QUEUE_FLUSH, null, id) != TextToSpeech.SUCCESS) Ecran.dire("dit", id);
    }

    /** La voix et la vitesse choisies dans les réglages. */
    private void regler() {
        JSONObject r = Planning.reglages(e);
        float v = (float) Math.max(0.5, Math.min(2, r.optDouble("vitesse", 1)));
        if (v != vitesse) { vitesse = v; parole.setSpeechRate(v); }
        String nom = r.optString("voix");
        if (nom.equals(voix)) return;
        voix = nom;
        for (Voice x : francaises()) if (x.getName().equals(nom)) { parole.setVoice(x); return; }
        parole.setLanguage(Locale.FRANCE);
    }

    private List<Voice> francaises() {
        List<Voice> l = new ArrayList<>();
        try {
            if (etat == PRETE && parole.getVoices() != null) for (Voice v : parole.getVoices())
                if ("fr".equals(v.getLocale().getLanguage()) && !v.isNetworkConnectionRequired() && !v.getName().endsWith("-language") && (v.getFeatures() == null || !v.getFeatures().contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED))) l.add(v);
        } catch (RuntimeException x) { Log.w("Fanal", "Liste des voix : " + x); } // certains moteurs répondent mal
        l.sort((a, b) -> { int p = Boolean.compare("FR".equals(b.getLocale().getCountry()), "FR".equals(a.getLocale().getCountry())); return p != 0 ? p : a.getName().compareTo(b.getName()); });
        return l;
    }

    String liste() {
        JSONArray a = new JSONArray();
        int n = 0;
        try { for (Voice v : francaises()) { String pays = v.getLocale().getCountry(); a.put(new JSONObject().put("nom", v.getName()).put("titre", "Voix " + ++n + ("CA".equals(pays) ? " (Québec)" : ""))); } } catch (JSONException x) { throw new IllegalStateException(x); }
        return a.toString();
    }

    void taire() { attente.clear(); if (parole != null) parole.stop(); }

    // ---------- Écouter ----------

    boolean entend() { return SpeechRecognizer.isRecognitionAvailable(e); }
    boolean ecoute() { return ecoute; }

    void ecouter() {
        if (e.checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) { erreur("micro"); return; }
        if (!entend()) { erreur("service"); return; }
        reprises = 0; dernier = ""; ecoute = true;
        h.removeCallbacks(demarrer);
        h.postDelayed(demarrer, 180); // laisse finir la voix, pour qu'il ne s'entende pas lui-même
    }

    private void demarrer() {
        if (!ecoute) return;
        if (oreille == null) { oreille = SpeechRecognizer.createSpeechRecognizer(e); oreille.setRecognitionListener(this); }
        depart = SystemClock.elapsedRealtime();
        try {
            oreille.startListening(new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM).putExtra(RecognizerIntent.EXTRA_LANGUAGE, "fr-FR")
                .putExtra(RecognizerIntent.EXTRA_CALLING_PACKAGE, e.getPackageName()).putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true).putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1));
        } catch (RuntimeException x) { Log.w("Fanal", "Écoute impossible : " + x); erreur("service"); }
    }

    private void recommencer(int ms) {
        reprises++;
        if (oreille != null) { oreille.destroy(); oreille = null; }
        h.removeCallbacks(demarrer); h.postDelayed(demarrer, ms);
    }

    void silence() { ecoute = false; h.removeCallbacks(demarrer); if (oreille != null) oreille.cancel(); }

    void fermer() { silence(); if (oreille != null) { oreille.destroy(); oreille = null; } if (parole != null) { parole.stop(); parole.shutdown(); parole = null; } etat = PREPARE; }

    private static String premier(Bundle b) { ArrayList<String> l = b == null ? null : b.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION); return l == null || l.isEmpty() || l.get(0) == null ? "" : l.get(0).trim(); }

    private void entendu(String texte, boolean partiel) { try { Ecran.dire("entendu", new JSONObject().put("texte", texte).put("partiel", partiel)); } catch (JSONException x) { throw new IllegalStateException(x); } }

    private void erreur(String quoi) { ecoute = false; try { Ecran.dire("entendu", new JSONObject().put("texte", "").put("erreur", quoi)); } catch (JSONException x) { throw new IllegalStateException(x); } }

    @Override public void onPartialResults(Bundle b) { String t = premier(b); if (ecoute && !t.isEmpty() && !t.equals(dernier)) { dernier = t; entendu(t, true); } }

    @Override public void onResults(Bundle b) { if (!ecoute) return; ecoute = false; String t = premier(b); entendu(t.isEmpty() ? dernier : t, false); }

    @Override public void onError(int n) {
        if (!ecoute) return;
        boolean vide = n == SpeechRecognizer.ERROR_NO_MATCH || n == SpeechRecognizer.ERROR_SPEECH_TIMEOUT;
        if (!dernier.isEmpty()) { ecoute = false; entendu(dernier, false); return; } // il a compris quelque chose avant l'erreur : on le garde
        if (reprises < 3 && (vide && SystemClock.elapsedRealtime() - depart < VITE || n == SpeechRecognizer.ERROR_RECOGNIZER_BUSY || n == SpeechRecognizer.ERROR_CLIENT || n == 11 /* service déconnecté */)) { recommencer(350); return; }
        if (vide) { ecoute = false; entendu("", false); return; }
        Log.w("Fanal", "Écoute : erreur " + n);
        erreur(n == SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS ? "micro" : "service");
    }

    @Override public void onRmsChanged(float db) {
        long t = SystemClock.elapsedRealtime();
        if (!ecoute || t - volume < 90) return;
        volume = t;
        Ecran.dire("volume", Math.round(Math.max(0, Math.min(1, (db + 2) / 12)) * 100) / 100.0);
    }

    @Override public void onReadyForSpeech(Bundle b) {}
    @Override public void onBeginningOfSpeech() {}
    @Override public void onBufferReceived(byte[] b) {}
    @Override public void onEndOfSpeech() {}
    @Override public void onEvent(int n, Bundle b) {}
}

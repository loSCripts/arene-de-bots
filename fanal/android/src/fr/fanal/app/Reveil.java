package fr.fanal.app;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/** Reçoit les réveils du téléphone : l'heure d'un appel, un rappel, un redémarrage, un changement d'heure. */
public final class Reveil extends BroadcastReceiver {
    static final String SONNER = "fr.fanal.app.SONNER", PREVENIR = "fr.fanal.app.PREVENIR", REFUSER = "fr.fanal.app.REFUSER", PLUS_TARD = "fr.fanal.app.PLUS_TARD";

    @Override public void onReceive(Context c, Intent i) {
        String quoi = String.valueOf(i.getAction());
        Avis.canaux(c);
        switch (quoi) {
            case SONNER: sonner(c); break;
            case PREVENIR: Planning.rappeler(c); break;
            case REFUSER: Sonnerie.finir(true); break;
            case PLUS_TARD: Sonnerie.plusTard(c); break;
            case Intent.ACTION_BOOT_COMPLETED: case Intent.ACTION_MY_PACKAGE_REPLACED: Planning.reprendre(c); Releve.planifier(c); break;
            default: Planning.prevoir(c); // l'heure, le fuseau ou l'autorisation des réveils a changé
        }
    }

    private static void sonner(Context c) {
        Calcul.Appel a = Planning.sonner(c);
        if (a == null || Sonnerie.occupee()) return;
        if (Sonnerie.autreAppel(c)) Planning.repousser(c, a.id, 5, a.essai); // tu es déjà au téléphone : on ne te coupe pas
        else Sonnerie.sonner(c, a.id, a.essai);
    }
}

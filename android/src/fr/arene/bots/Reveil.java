package fr.arene.bots;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/** Relance le suivi après un redémarrage ou une mise à jour, et réveille le téléphone écran éteint. */
public final class Reveil extends BroadcastReceiver {
    static final String TOUR = "fr.arene.bots.TOUR", MASQUER = "fr.arene.bots.MASQUER";

    @Override public void onReceive(Context c, Intent i) {
        if (MASQUER.equals(i.getAction())) new Reglages(c).masquer(true);
        else if (TOUR.equals(i.getAction())) Suivi.reveiller(c);
        else { Avis.canaux(c); new Reglages(c).masquer(false); Suivi.lancer(c); }
    }
}

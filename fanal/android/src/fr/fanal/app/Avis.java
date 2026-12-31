package fr.fanal.app;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Person;
import android.content.Context;
import android.content.Intent;
import android.graphics.drawable.Icon;
import android.os.Build;

/** Les notifications : l'appel qui sonne, l'appel manqué, l'argent reçu et les petits rappels. */
final class Avis {
    static final int APPEL = 1, MANQUE = 2, PAIEMENT = 3, IA = 4, RAPPEL = 100;
    private static final int BLEU = 0xff2f6bff;

    private Avis() {}

    static void canaux(Context c) {
        // La sonnerie est jouée par l'application, pour durer tout l'appel : ce canal reste donc muet, mais s'affiche par-dessus tout.
        canal(c, "appels", "Appels", NotificationManager.IMPORTANCE_HIGH, "Quand Fanal t'appelle.", false, true);
        canal(c, "encours", "Appel en cours", NotificationManager.IMPORTANCE_LOW, "Affichée pendant que tu parles avec Fanal.", false, true);
        canal(c, "manques", "Appels manqués", NotificationManager.IMPORTANCE_DEFAULT, "Quand tu n'as pas répondu.", true, true);
        canal(c, "argent", "Argent reçu", NotificationManager.IMPORTANCE_DEFAULT, "Quand un paiement arrive sur un compte relié.", true, false);
        canal(c, "rappels", "Rappels", NotificationManager.IMPORTANCE_HIGH, "Les messages que tu demandes avec un bloc.", true, false);
        canal(c, "ia", "Réponses de l'IA", NotificationManager.IMPORTANCE_DEFAULT, "Quand l'IA a fini un travail.", true, false);
    }

    private static void canal(Context c, String id, String nom, int force, String quoi, boolean son, boolean public_) {
        NotificationChannel k = new NotificationChannel(id, nom, force);
        k.setDescription(quoi); k.setShowBadge(son);
        if (!son) { k.setSound(null, null); k.enableVibration(false); }
        if (public_) k.setLockscreenVisibility(Notification.VISIBILITY_PUBLIC);
        c.getSystemService(NotificationManager.class).createNotificationChannel(k);
    }

    static boolean permises(Context c) {
        NotificationManager m = c.getSystemService(NotificationManager.class);
        NotificationChannel k = m.getNotificationChannel("appels");
        return m.areNotificationsEnabled() && (k == null || k.getImportance() >= NotificationManager.IMPORTANCE_HIGH);
    }

    /** Ouvre l'application sur un écran précis. */
    static PendingIntent ecran(Context c, String route) {
        return PendingIntent.getActivity(c, 0, new Intent(c, Ecran.class).setAction("ouvrir." + route).putExtra("route", route).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK), PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    }

    private static PendingIntent ordre(Context c, String action) { return PendingIntent.getBroadcast(c, 0, new Intent(c, Reveil.class).setAction(action), PendingIntent.FLAG_IMMUTABLE); }

    private static Notification.Action bouton(Context c, String texte, PendingIntent i) { return new Notification.Action.Builder(Icon.createWithResource(c, R.drawable.barre), texte, i).build(); }

    /** L'appel qui sonne. Si l'application est déjà à l'écran, elle s'en charge : la notification reste discrète. */
    static Notification sonne(Context c, String id, String nom, boolean discret) {
        PendingIntent repondre = ecran(c, "decroche/" + id), refuser = ordre(c, Reveil.REFUSER), montrer = ecran(c, "appel/" + id);
        Notification.Builder n = base(c, discret ? "encours" : "appels", nom, "Fanal t'appelle", montrer).setOngoing(true).setCategory(Notification.CATEGORY_CALL);
        if (!discret) n.setFullScreenIntent(montrer, true);
        if (Build.VERSION.SDK_INT >= 31) n.setStyle(Notification.CallStyle.forIncomingCall(personne(c, nom), refuser, repondre)).addAction(bouton(c, "10 min", ordre(c, Reveil.PLUS_TARD)));
        else n.addAction(bouton(c, "Refuser", refuser)).addAction(bouton(c, "Dans 10 min", ordre(c, Reveil.PLUS_TARD))).addAction(bouton(c, "Répondre", repondre));
        return immediate(n);
    }

    static Notification encours(Context c, long debut) {
        PendingIntent retour = PendingIntent.getActivity(c, 0, new Intent(c, Ecran.class).setAction("revenir").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK), PendingIntent.FLAG_IMMUTABLE), raccrocher = ordre(c, Reveil.REFUSER);
        Notification.Builder n = base(c, "encours", "Fanal", "Appel en cours", retour).setOngoing(true).setCategory(Notification.CATEGORY_CALL).setUsesChronometer(true).setShowWhen(true).setWhen(debut);
        if (Build.VERSION.SDK_INT >= 31) n.setStyle(Notification.CallStyle.forOngoingCall(personne(c, "Fanal"), raccrocher)); else n.addAction(bouton(c, "Raccrocher", raccrocher));
        return immediate(n);
    }

    private static Person personne(Context c, String nom) { return new Person.Builder().setName(nom.isEmpty() ? "Fanal" : nom).setIcon(Icon.createWithResource(c, R.mipmap.icone)).setImportant(true).build(); }

    private static Notification immediate(Notification.Builder n) { if (Build.VERSION.SDK_INT >= 31) n.setForegroundServiceBehavior(Notification.FOREGROUND_SERVICE_IMMEDIATE); return n.build(); }

    private static Notification.Builder base(Context c, String canal, String titre, String texte, PendingIntent i) {
        return new Notification.Builder(c, canal).setSmallIcon(R.drawable.barre).setColor(BLEU).setContentTitle(titre).setContentText(texte).setContentIntent(i);
    }

    private static void poser(Context c, int numero, Notification.Builder n, String texte) { c.getSystemService(NotificationManager.class).notify(numero, n.setStyle(new Notification.BigTextStyle().bigText(texte)).setAutoCancel(true).build()); }

    static void manque(Context c, String id, String nom, String suite) {
        poser(c, MANQUE, base(c, "manques", "Appel manqué", nom + suite, ecran(c, "accueil")).setCategory(Notification.CATEGORY_MISSED_CALL).addAction(bouton(c, "Rappeler maintenant", ecran(c, "decroche/" + id))), nom + suite);
    }

    static void effacer(Context c, int numero) { c.getSystemService(NotificationManager.class).cancel(numero); }

    static void paiement(Context c, String titre, String texte) { poser(c, PAIEMENT + (int) (System.currentTimeMillis() / 1000 % 80) + 10, base(c, "argent", titre, texte, ecran(c, "compte/faucetpay")), texte); }

    static void rappel(Context c, int numero, String texte) { poser(c, RAPPEL + numero, base(c, "rappels", "Fanal", texte, ecran(c, "accueil")).setCategory(Notification.CATEGORY_REMINDER), texte); }

    static void ia(Context c, String titre, String texte, String route) { poser(c, IA, base(c, "ia", titre, texte, ecran(c, route)), texte); }
}

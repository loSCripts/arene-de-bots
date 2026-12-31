package fr.arene.bots;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.Shader;
import android.graphics.drawable.Icon;
import android.os.Build;
import android.view.View;
import android.widget.RemoteViews;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.List;
import java.util.Locale;

/** Les notifications : celle qui change en direct, et les alertes qui sonnent. */
final class Avis {
    static final int DIRECT = 1, ALERTE = 2;
    private static final int GAIN = 0xff007a4b, PERTE = 0xffc5202c, BLEU = 0xff2f6bff; // les alertes, sur le fond du téléphone
    private static final int GAIN_NOIR = 0xff2ee59d, PERTE_NOIR = 0xffff6f7a, NUL_NOIR = 0xfff5f6f8; // le suivi en direct, sur nos cases noires
    private static final int[][] CASES = {
        {R.id.case1, R.id.nom1, R.id.montant1, R.id.part1, R.id.courbe1}, {R.id.case2, R.id.nom2, R.id.montant2, R.id.part2, R.id.courbe2}, {R.id.case3, R.id.nom3, R.id.montant3, R.id.part3, R.id.courbe3}};

    private Avis() {}

    static void canaux(Context c) {
        NotificationManager m = c.getSystemService(NotificationManager.class);
        NotificationChannel direct = new NotificationChannel("direct", "Suivi en direct", NotificationManager.IMPORTANCE_DEFAULT);
        direct.setDescription("Tes gains, mis à jour en permanence, sans son.");
        direct.setSound(null, null); direct.enableVibration(false); direct.setShowBadge(false); direct.setLockscreenVisibility(Notification.VISIBILITY_PUBLIC);
        NotificationChannel veille = new NotificationChannel("veille", "Surveillance", NotificationManager.IMPORTANCE_MIN);
        veille.setDescription("Affichée quand le suivi en direct est coupé mais que les alertes sont actives."); veille.setShowBadge(false);
        NotificationChannel alertes = new NotificationChannel("alertes", "Alertes de gains et de pertes", NotificationManager.IMPORTANCE_HIGH);
        alertes.setDescription("Quand il se passe quelque chose d'important."); alertes.setLockscreenVisibility(Notification.VISIBILITY_PUBLIC);
        m.createNotificationChannel(direct); m.createNotificationChannel(veille); m.createNotificationChannel(alertes);
    }

    static PendingIntent ouvrir(Context c, String route) {
        Intent i = new Intent(c, Ecran.class).setAction("ouvrir." + route).putExtra("route", route).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        return PendingIntent.getActivity(c, 0, i, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    }

    static Notification veille(Context c, String texte) {
        Notification.Builder n = new Notification.Builder(c, "veille").setSmallIcon(R.drawable.barre_egal).setContentTitle("Arène de bots").setContentText(texte).setContentIntent(ouvrir(c, "accueil")).setOngoing(true).setShowWhen(false);
        if (Build.VERSION.SDK_INT >= 31) n.setForegroundServiceBehavior(Notification.FOREGROUND_SERVICE_IMMEDIATE);
        return n.build();
    }

    /** La notification qui change toute seule : une case noire par partie, chaque montant en vert ou en rouge. */
    static Notification direct(Context c, Calcul.Partie p, List<Calcul.Vue> vues, long quand, boolean enLigne) {
        int s = Calcul.signe(Calcul.somme(vues));
        String heure = new SimpleDateFormat("HH:mm:ss", Locale.FRANCE).format(new Date(quand));
        String etat = !p.enCours ? "Partie finie" : enLigne ? "En direct à " + heure : "Hors connexion depuis " + heure;
        RemoteViews petit = new RemoteViews(c.getPackageName(), R.layout.direct_petit), grand = new RemoteViews(c.getPackageName(), R.layout.direct_grand);
        StringBuilder resume = new StringBuilder();
        for (int i = 0; i < CASES.length; i++) {
            int[] ou = CASES[i];
            boolean la = i < vues.size();
            for (RemoteViews r : new RemoteViews[] {petit, grand}) r.setViewVisibility(ou[0], la ? View.VISIBLE : View.GONE);
            if (!la) continue;
            Calcul.Vue v = vues.get(i);
            int couleur = v.gain >= 0.005 ? GAIN_NOIR : v.gain <= -0.005 ? PERTE_NOIR : NUL_NOIR;
            String nom = vues.size() == 1 ? "Tes bots" : Calcul.partie(v.panier), montant = Calcul.ecart(v.gain);
            for (RemoteViews r : new RemoteViews[] {petit, grand}) { r.setTextViewText(ou[1], nom); r.setTextViewText(ou[2], montant); r.setTextColor(ou[2], couleur); }
            grand.setTextViewText(ou[3], Calcul.pourcent(v.part)); grand.setTextColor(ou[3], couleur);
            grand.setImageViewBitmap(ou[4], courbe(v.courbe, 300, 90)); grand.setInt(ou[4], "setColorFilter", couleur);
            resume.append(i == 0 ? "" : ", ").append(nom).append(' ').append(montant);
        }
        grand.setTextViewText(R.id.etat, etat);

        Notification.Builder n = new Notification.Builder(c, "direct")
            .setSmallIcon(s > 0 ? R.drawable.barre_hausse : s < 0 ? R.drawable.barre_baisse : R.drawable.barre_egal)
            .setColorized(true).setColor(Color.BLACK) // fond noir, même si le téléphone est réglé en clair
            .setContentTitle(resume).setContentText(etat) // lus par les montres et les lecteurs d'écran
            .setStyle(new Notification.DecoratedCustomViewStyle()).setCustomContentView(petit).setCustomBigContentView(grand)
            .setContentIntent(ouvrir(c, "accueil"))
            .setDeleteIntent(PendingIntent.getBroadcast(c, 1, new Intent(c, Reveil.class).setAction(Reveil.MASQUER), PendingIntent.FLAG_IMMUTABLE))
            .setOnlyAlertOnce(true).setOngoing(true).setShowWhen(false).setVisibility(Notification.VISIBILITY_PUBLIC).setCategory(Notification.CATEGORY_STATUS);
        if (Build.VERSION.SDK_INT >= 31) n.setForegroundServiceBehavior(Notification.FOREGROUND_SERVICE_IMMEDIATE);
        return n.build();
    }

    /** Une alerte qui sonne. S'il se passe plusieurs choses en même temps, elles tiennent dans une seule. */
    static void alerter(Context c, List<Calcul.Evenement> l) {
        Calcul.Evenement e = l.get(0);
        StringBuilder suite = new StringBuilder(e.texte);
        for (int i = 1; i < l.size() && i < 5; i++) suite.append('\n').append(l.get(i).titre).append('.');
        if (l.size() > 5) suite.append("\nEt ").append(l.size() - 5).append(" autre").append(l.size() > 6 ? "s" : "").append(" changement").append(l.size() > 6 ? "s" : "").append('.');
        new Reglages(c).noter(e.titre, suite.toString().replace('\n', ' '), System.currentTimeMillis());
        Notification n = new Notification.Builder(c, "alertes")
            .setSmallIcon(e.sens > 0 ? R.drawable.barre_hausse : e.sens < 0 ? R.drawable.barre_baisse : R.drawable.barre_egal)
            .setColor(e.sens < 0 ? PERTE : e.sens > 0 ? GAIN : Color.GRAY).setLargeIcon(pastille(e.sens))
            .setContentTitle(e.titre).setContentText(e.texte).setStyle(new Notification.BigTextStyle().bigText(suite))
            .setContentIntent(ouvrir(c, e.route)).setAutoCancel(true).setVisibility(Notification.VISIBILITY_PUBLIC).setCategory(Notification.CATEGORY_STATUS).build();
        c.getSystemService(NotificationManager.class).notify(ALERTE, n);
    }

    /** La courbe, dessinée en blanc : la couleur est posée ensuite, selon le gain. */
    private static Bitmap courbe(double[] v, int L, int H) {
        Bitmap b = Bitmap.createBitmap(L, H, Bitmap.Config.ARGB_8888);
        if (v.length < 2) return b;
        Canvas c = new Canvas(b);
        double bas = 0, haut = 0;
        for (double x : v) { bas = Math.min(bas, x); haut = Math.max(haut, x); }
        double ampleur = haut - bas == 0 ? 1 : haut - bas;
        float marge = 9, large = L - 2 * marge, hauteur = H - 2 * marge, zero = (float) (marge + haut / ampleur * hauteur), x = marge, y = zero;
        Path ligne = new Path();
        for (int i = 0; i < v.length; i++) {
            x = marge + large * i / (v.length - 1); y = (float) (marge + (haut - v[i]) / ampleur * hauteur);
            if (i == 0) ligne.moveTo(x, y); else ligne.lineTo(x, y);
        }
        Path aire = new Path(ligne);
        aire.lineTo(x, H); aire.lineTo(marge, H); aire.close();
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        p.setShader(new LinearGradient(0, 0, 0, H, 0x50ffffff, 0x00ffffff, Shader.TileMode.CLAMP)); c.drawPath(aire, p);
        p.setShader(null); p.setStyle(Paint.Style.STROKE); p.setColor(0x60ffffff); p.setStrokeWidth(2); c.drawLine(0, zero, L, zero, p);
        p.setColor(Color.WHITE); p.setStrokeWidth(6); p.setStrokeJoin(Paint.Join.ROUND); p.setStrokeCap(Paint.Cap.ROUND); c.drawPath(ligne, p);
        p.setStyle(Paint.Style.FILL); c.drawCircle(x, y, 8, p);
        return b;
    }

    private static Icon pastille(int sens) {
        Bitmap b = Bitmap.createBitmap(144, 144, Bitmap.Config.ARGB_8888);
        Canvas c = new Canvas(b);
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        p.setColor(sens > 0 ? GAIN : sens < 0 ? PERTE : BLEU); c.drawCircle(72, 72, 72, p);
        p.setColor(Color.WHITE); p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(12); p.setStrokeCap(Paint.Cap.ROUND); p.setStrokeJoin(Paint.Join.ROUND);
        Path f = new Path();
        if (sens == 0) { f.moveTo(44, 58); f.lineTo(100, 58); f.moveTo(44, 86); f.lineTo(100, 86); }
        else { f.moveTo(72, 106); f.lineTo(72, 40); f.moveTo(46, 66); f.lineTo(72, 40); f.lineTo(98, 66); if (sens < 0) c.rotate(180, 72, 72); }
        c.drawPath(f, p);
        return Icon.createWithBitmap(b);
    }
}

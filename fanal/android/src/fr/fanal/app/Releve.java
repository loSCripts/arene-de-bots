package fr.fanal.app;

import android.app.job.JobInfo;
import android.app.job.JobParameters;
import android.app.job.JobScheduler;
import android.app.job.JobService;
import android.content.ComponentName;
import android.content.Context;

/** Relit tes comptes environ tous les quarts d'heure, même application fermée, et te prévient d'un paiement. */
public final class Releve extends JobService {
    private static final int TRAVAIL = 1;

    static void planifier(Context c) {
        JobScheduler s = c.getSystemService(JobScheduler.class);
        if (!Memoire.aCle(c, "faucetpay") && !Memoire.aCle(c, "adsterra") && !Memoire.aCle(c, "github")) { s.cancel(TRAVAIL); return; }
        if (s.getPendingJob(TRAVAIL) == null) s.schedule(new JobInfo.Builder(TRAVAIL, new ComponentName(c, Releve.class)).setPeriodic(15 * Calcul.MINUTE).setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY).setPersisted(true).build());
    }

    @Override public boolean onStartJob(JobParameters j) {
        new Thread(() -> { Avis.canaux(this); Comptes.relever(this); Boite.reveiller(this); Boite.avis(this); jobFinished(j, false); }).start();
        return true;
    }

    @Override public boolean onStopJob(JobParameters j) { return true; }
}

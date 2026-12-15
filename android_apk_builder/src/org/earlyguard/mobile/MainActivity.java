package org.earlyguard.mobile;

import android.Manifest;
import android.app.Activity;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.content.Context;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.graphics.Insets;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.view.ViewGroup;
import android.view.WindowInsets;
import android.webkit.GeolocationPermissions;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.LinearLayout;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.HashSet;
import java.util.Set;
import java.util.concurrent.atomic.AtomicInteger;

public class MainActivity extends Activity {
    private static final String DEFAULT_SERVER_URL = "http://192.168.37.239:8001";
    private static final String CHANNEL_ID = "earlyguard_warnings";

    private WebView webView;
    private final Handler pollHandler = new Handler(Looper.getMainLooper());
    private final Set<String> seenAlertIds = new HashSet<>();
    private final AtomicInteger notifSeq = new AtomicInteger(100);
    private boolean pollingActive = true;
    private boolean liveServerReachable = false;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        getWindow().setStatusBarColor(Color.parseColor("#0B1E38"));
        getWindow().setNavigationBarColor(Color.parseColor("#0B1E38"));

        createNotificationChannel();
        requestRuntimePermissions();

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(Color.parseColor("#0B1E38"));

        // Clean Android 10-15 edge-to-edge system bar & keyboard insets — NO extra "Server" bar!
        root.setOnApplyWindowInsetsListener((v, insets) -> {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                Insets bars = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.ime());
                v.setPadding(bars.left, bars.top, bars.right, bars.bottom);
            } else {
                v.setPadding(
                        insets.getSystemWindowInsetLeft(),
                        insets.getSystemWindowInsetTop(),
                        insets.getSystemWindowInsetRight(),
                        insets.getSystemWindowInsetBottom()
                );
            }
            return insets;
        });

        webView = new WebView(this);
        WebSettings ws = webView.getSettings();
        ws.setJavaScriptEnabled(true);
        ws.setDomStorageEnabled(true);
        ws.setDatabaseEnabled(true);
        ws.setGeolocationEnabled(true);
        ws.setUseWideViewPort(true);
        ws.setLoadWithOverviewMode(true);
        ws.setSupportZoom(false);
        ws.setBuiltInZoomControls(false);
        ws.setTextZoom(100);
        ws.setAllowFileAccess(true);
        ws.setAllowFileAccessFromFileURLs(true);
        ws.setAllowUniversalAccessFromFileURLs(true);
        ws.setCacheMode(WebSettings.LOAD_DEFAULT);
        ws.setMixedContentMode(WebSettings.MIXED_CONTENT_COMPATIBILITY_MODE);
        webView.addJavascriptInterface(new NativeBridge(), "EarlyGuardAndroid");

        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onGeolocationPermissionsShowPrompt(String origin, GeolocationPermissions.Callback callback) {
                callback.invoke(origin, true, false);
            }
        });

        webView.setWebViewClient(new WebViewClient() {
            @Override
            public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                if (request.isForMainFrame() && !request.getUrl().toString().startsWith("file://")) {
                    webView.loadUrl("file:///android_asset/index.html");
                }
            }
        });

        root.addView(webView, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        setContentView(root);

        // Silently connect to live backend if reachable on same network; otherwise launch cleanly from bundled app
        new Thread(() -> {
            boolean reachable = false;
            try {
                HttpURLConnection conn = (HttpURLConnection) new URL(DEFAULT_SERVER_URL + "/health").openConnection();
                conn.setConnectTimeout(1500);
                conn.setReadTimeout(1500);
                reachable = (conn.getResponseCode() == 200);
                conn.disconnect();
            } catch (Exception ignored) {
                reachable = false;
            }
            liveServerReachable = reachable;
            runOnUiThread(() -> {
                if (liveServerReachable) {
                    webView.loadUrl(DEFAULT_SERVER_URL + "/admin");
                } else {
                    webView.loadUrl("file:///android_asset/index.html");
                }
            });
        }).start();

        startAutomaticAlertMonitor();
    }

    private void requestRuntimePermissions() {
        java.util.List<String> perms = new java.util.ArrayList<>();
        if (checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) != PackageManager.PERMISSION_GRANTED) {
            perms.add(Manifest.permission.ACCESS_FINE_LOCATION);
        }
        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            perms.add(Manifest.permission.POST_NOTIFICATIONS);
        }
        if (!perms.isEmpty()) {
            requestPermissions(perms.toArray(new String[0]), 101);
        }
    }

    private void createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            NotificationChannel ch = new NotificationChannel(
                    CHANNEL_ID,
                    "EarlyGuard Automated Warnings",
                    NotificationManager.IMPORTANCE_HIGH
            );
            ch.setDescription("Automatic flood, landslide, and motorcycle crash early warnings");
            ch.enableVibration(true);
            NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm != null) nm.createNotificationChannel(ch);
        }
    }

    private void postSystemNotification(String title, String body, String severity) {
        NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm == null) return;
        Notification.Builder b = Build.VERSION.SDK_INT >= Build.VERSION_CODES.O
                ? new Notification.Builder(this, CHANNEL_ID)
                : new Notification.Builder(this);
        b.setSmallIcon(R.mipmap.ic_launcher)
                .setContentTitle(title)
                .setContentText(body)
                .setStyle(new Notification.BigTextStyle().bigText(body))
                .setAutoCancel(true);
        nm.notify(notifSeq.incrementAndGet(), b.build());

        if ("critical".equalsIgnoreCase(severity) || "high".equalsIgnoreCase(severity)) {
            Vibrator vib = (Vibrator) getSystemService(Context.VIBRATOR_SERVICE);
            if (vib != null && vib.hasVibrator()) {
                vib.vibrate(VibrationEffect.createOneShot(450, VibrationEffect.DEFAULT_AMPLITUDE));
            }
        }
    }

    private void startAutomaticAlertMonitor() {
        Runnable task = new Runnable() {
            @Override
            public void run() {
                if (!pollingActive) return;
                if (liveServerReachable) {
                    new Thread(() -> {
                        try {
                            HttpURLConnection conn = (HttpURLConnection) new URL(DEFAULT_SERVER_URL + "/api/v1/alerts?status=active").openConnection();
                            conn.setConnectTimeout(3000);
                            conn.setReadTimeout(3000);
                            if (conn.getResponseCode() == 200) {
                                BufferedReader br = new BufferedReader(new InputStreamReader(conn.getInputStream()));
                                StringBuilder sb = new StringBuilder();
                                String line;
                                while ((line = br.readLine()) != null) sb.append(line);
                                br.close();
                                JSONArray arr = new JSONArray(sb.toString());
                                for (int i = 0; i < arr.length(); i++) {
                                    JSONObject a = arr.getJSONObject(i);
                                    String id = a.optString("id");
                                    String risk = a.optString("risk_level", "moderate");
                                    if (!seenAlertIds.contains(id)) {
                                        seenAlertIds.add(id);
                                        if ("high".equalsIgnoreCase(risk) || "critical".equalsIgnoreCase(risk)) {
                                            String title = a.optString("title", "EarlyGuard Warning");
                                            String msg = a.optString("message", "");
                                            runOnUiThread(() -> postSystemNotification(title, msg, risk));
                                        }
                                    }
                                }
                            }
                            conn.disconnect();
                        } catch (Exception ignored) {}
                    }).start();
                } else if (!seenAlertIds.contains("auto-init-warn")) {
                    // Deliver initial active Rwenzori high-risk landslide/flood warning automatically
                    seenAlertIds.add("auto-init-warn");
                    postSystemNotification(
                            "EarlyGuard Automated Warning",
                            "High Landslide Risk at Bubukwanga Hillside (73.4% soil moisture) & River Nyamwamba watch active.",
                            "high"
                    );
                }
                pollHandler.postDelayed(this, 35000);
            }
        };
        pollHandler.postDelayed(task, 6000);
    }

    @Override
    public void onBackPressed() {
        if (webView != null && webView.canGoBack()) {
            webView.goBack();
        } else {
            super.onBackPressed();
        }
    }

    @Override
    protected void onDestroy() {
        pollingActive = false;
        pollHandler.removeCallbacksAndMessages(null);
        super.onDestroy();
    }

    public class NativeBridge {
        @JavascriptInterface
        public void showNotification(String title, String body, String severity) {
            runOnUiThread(() -> postSystemNotification(title, body, severity));
        }
    }
}

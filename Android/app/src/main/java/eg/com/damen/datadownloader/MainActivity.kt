package eg.com.damen.datadownloader

import android.app.Activity
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.text.InputType
import android.view.Gravity
import android.view.View
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast
import android.util.Base64
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

class MainActivity : Activity() {
    private val portalUrl = "https://apps.damen.com.eg/home"
    private val storeUrl = "https://docs.google.com/spreadsheets/d/1baqVJuhcZCD08RwQ1lb_19pPcwMxS6iXnJjnDA8owb4/edit?gid=0#gid=0"
    private val inventoryUrl = "https://docs.google.com/spreadsheets/d/1J8LWHvb2ajFH66f19df2uq7hZIds8cat02UtDDITyg/edit?gid=1409278387#gid=1409278387"

    private data class CredentialFields(val username: EditText, val password: EditText)
    private val credentialFields = mutableMapOf<String, CredentialFields>()
    private val keyAlias = "DamenDataDownloaderCredentialsKey"

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        render()
        loadCredentials()
    }

    private fun render() {
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            layoutDirection = View.LAYOUT_DIRECTION_RTL
            setPadding(36, 32, 36, 24)
            setBackgroundColor(0xFFF4F7FB.toInt())
        }
        val scroll = ScrollView(this)
        val content = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            layoutDirection = View.LAYOUT_DIRECTION_RTL
        }
        content.addView(text("Damen Data Downloader", 25, 0xFF123B69.toInt(), true))
        content.addView(text("تنزيل تقارير ضامن وملفات Google Sheets", 14, 0xFF526477.toInt()))
        content.addView(spacer(16))
        content.addView(text("بيانات حسابات بوابة ضامن", 19, 0xFF123B69.toInt(), true))
        content.addView(text("أدخل بيانات كل حساب مرة واحدة ثم اضغط حفظ / تحديث. تُشفّر البيانات على الهاتف ولا تُرسل إلى أي جهة.", 13, 0xFF526477.toInt()))
        content.addView(accountPanel("normal", "الحساب المعتاد"))
        content.addView(accountPanel("merchants", "الحساب الثاني — تقرير التجار والمحصلين فقط"))
        content.addView(text("ملاحظة: عند فتح البوابة في المتصفح الخارجي، يمكنك نسخ اسم المستخدم وكلمة المرور من أزرار النسخ أسفل كل حساب وإدخالهما في صفحة الدخول.", 12, 0xFF8A4B08.toInt()))
        content.addView(spacer(14))
        content.addView(text("بوابة ضامن", 19, 0xFF123B69.toInt(), true))
        listOf("تقرير التجار والمحصلين", "تقرير التحويلات", "تقرير المعاملات").forEach { content.addView(statusRow(it)) }
        content.addView(actionButton("فتح بوابة ضامن وتسجيل الدخول") { open(portalUrl) })
        content.addView(spacer(20))
        content.addView(text("Google Sheets", 19, 0xFF123B69.toInt(), true))
        content.addView(statusRow("Damen's Store - 2"))
        content.addView(statusRow("جرد المخزن"))
        content.addView(actionButton("فتح ملف Damen's Store - 2") { open(storeUrl) })
        content.addView(actionButton("فتح ملف جرد المخزن") { open(inventoryUrl) })
        content.addView(spacer(20))
        content.addView(text("حالة النسخة", 16, 0xFF123B69.toInt(), true))
        content.addView(text("هذه النسخة تتيح حفظ بيانات حسابَي ضامن بشكل مشفر وفتح المصادر. التنزيل الآلي للتقارير وملفات Sheets لم يُفعّل بعد في Android.", 14, 0xFF8A4B08.toInt()))
        content.addView(spacer(12))
        content.addView(text("الإصدار 0.2.0 • Android 8 وما بعده", 12, 0xFF667788.toInt()))
        scroll.addView(content)
        root.addView(scroll)
        setContentView(root)
    }

    private fun accountPanel(profile: String, title: String): View {
        val panel = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            layoutDirection = View.LAYOUT_DIRECTION_RTL
            setPadding(18, 14, 18, 14)
            setBackgroundColor(0xFFFFFFFF.toInt())
        }
        panel.addView(text(title, 16, 0xFF243447.toInt(), true))
        val username = EditText(this).apply {
            hint = "اسم المستخدم"
            setSingleLine(true)
            textSize = 15f
            inputType = InputType.TYPE_CLASS_TEXT
        }
        val password = EditText(this).apply {
            hint = "كلمة المرور"
            singleLine = true
            textSize = 15f
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
        }
        credentialFields[profile] = CredentialFields(username, password)
        panel.addView(username)
        panel.addView(password)
        panel.addView(actionButton("حفظ / تحديث بيانات الحساب") { saveCredentials(profile) })
        val copyRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            layoutDirection = View.LAYOUT_DIRECTION_RTL
        }
        copyRow.addView(actionButton("نسخ اسم المستخدم") { copyCredential(profile, false) }, LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f))
        copyRow.addView(actionButton("نسخ كلمة المرور") { copyCredential(profile, true) }, LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f))
        panel.addView(copyRow)
        val params = LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT)
        params.setMargins(0, 8, 0, 8)
        panel.layoutParams = params
        return panel
    }

    private fun loadCredentials() {
        credentialFields.forEach { (profile, fields) ->
            try {
                fields.username.setText(decryptValue("credentials", "$profile.username") ?: "")
                fields.password.setText(decryptValue("credentials", "$profile.password") ?: "")
            } catch (_: Exception) {
                Toast.makeText(this, "تعذر قراءة بيانات $profile المحفوظة", Toast.LENGTH_LONG).show()
            }
        }
    }

    private fun saveCredentials(profile: String) {
        val fields = credentialFields[profile] ?: return
        val username = fields.username.text.toString().trim()
        val password = fields.password.text.toString()
        if (username.isEmpty() || password.isEmpty()) {
            Toast.makeText(this, "أدخل اسم المستخدم وكلمة المرور أولاً", Toast.LENGTH_SHORT).show()
            return
        }
        try {
            encryptValue("credentials", "$profile.username", username)
            encryptValue("credentials", "$profile.password", password)
            Toast.makeText(this, "تم حفظ بيانات الحساب على الهاتف بشكل مشفر", Toast.LENGTH_LONG).show()
        } catch (e: Exception) {
            Toast.makeText(this, "تعذر حفظ البيانات: ${e.message ?: "خطأ غير معروف"}", Toast.LENGTH_LONG).show()
        }
    }

    private fun copyCredential(profile: String, password: Boolean) {
        val fields = credentialFields[profile] ?: return
        val value = if (password) fields.password.text.toString() else fields.username.text.toString()
        if (value.isEmpty()) {
            Toast.makeText(this, "لا توجد بيانات لنسخها", Toast.LENGTH_SHORT).show()
            return
        }
        val clipboard = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
        clipboard.setPrimaryClip(ClipData.newPlainText("Damen account", value))
        Toast.makeText(this, "تم النسخ. الصق البيانات في صفحة تسجيل الدخول", Toast.LENGTH_SHORT).show()
    }

    private fun getOrCreateKey(): SecretKey {
        val keyStore = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        val existing = keyStore.getKey(keyAlias, null) as? SecretKey
        if (existing != null) return existing
        val generator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")
        generator.init(
            KeyGenParameterSpec.Builder(
                keyAlias,
                KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT
            )
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setRandomizedEncryptionRequired(true)
                .build()
        )
        return generator.generateKey()
    }

    private fun encryptValue(group: String, name: String, value: String) {
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.ENCRYPT_MODE, getOrCreateKey())
        val encrypted = cipher.doFinal(value.toByteArray(Charsets.UTF_8))
        val combined = cipher.iv + encrypted
        val encoded = Base64.encodeToString(combined, Base64.NO_WRAP)
        getSharedPreferences("secure_local_store", Context.MODE_PRIVATE)
            .edit().putString("$group.$name", encoded).apply()
    }

    private fun decryptValue(group: String, name: String): String? {
        val encoded = getSharedPreferences("secure_local_store", Context.MODE_PRIVATE)
            .getString("$group.$name", null) ?: return null
        val combined = Base64.decode(encoded, Base64.NO_WRAP)
        if (combined.size <= 12) return null
        val iv = combined.copyOfRange(0, 12)
        val encrypted = combined.copyOfRange(12, combined.size)
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.DECRYPT_MODE, getOrCreateKey(), GCMParameterSpec(128, iv))
        return String(cipher.doFinal(encrypted), Charsets.UTF_8)
    }

    private fun statusRow(label: String): View {
        val row = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            layoutDirection = View.LAYOUT_DIRECTION_RTL
            setPadding(18, 18, 18, 18)
            setBackgroundColor(0xFFFFFFFF.toInt())
        }
        row.addView(text(label, 15, 0xFF243447.toInt(), true), LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f))
        row.addView(text("لم يبدأ", 12, 0xFF7A8795.toInt()))
        return row
    }

    private fun actionButton(label: String, action: () -> Unit): View =
        Button(this).apply { text = label; isAllCaps = false; setOnClickListener { action() } }

    private fun text(value: String, size: Int, color: Int, bold: Boolean = false) =
        TextView(this).apply {
            text = value
            textSize = size.toFloat()
            setTextColor(color)
            if (bold) setTypeface(typeface, android.graphics.Typeface.BOLD)
            setPadding(0, 8, 0, 8)
            gravity = Gravity.RIGHT
        }

    private fun spacer(height: Int) = View(this).apply { layoutParams = LinearLayout.LayoutParams(1, height) }
    private fun open(url: String) { startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url))) }
}

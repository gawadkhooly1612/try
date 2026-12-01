package eg.com.damen.datadownloader

import android.app.Activity
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.view.Gravity
import android.view.View
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView

class MainActivity : Activity() {
    // Use the same known portal entry route as the Windows downloader.
    private val portalUrl = "https://apps.damen.com.eg/home"
    private val storeUrl = "https://docs.google.com/spreadsheets/d/1baqVJuhcZCD08RwQ1lb_19pPcwMxS6iXnJjnDA8owb4/edit?gid=0#gid=0"
    private val inventoryUrl = "https://docs.google.com/spreadsheets/d/1J8LWHvb2ajFH66f19df2uq7hZIds8cat02UtDDITyg/edit?gid=1409278387#gid=1409278387"

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        render()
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
        content.addView(spacer(22))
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
        content.addView(text("هذه نسخة تأسيسية: تفتح المصادر لتسجيل الدخول، ولم يتم تفعيل التنزيل الآلي أو حفظ الجلسات بعد.", 14, 0xFF8A4B08.toInt()))
        content.addView(spacer(12))
        content.addView(text("الإصدار 0.1.0 • Android 8 وما بعده", 12, 0xFF667788.toInt()))
        scroll.addView(content)
        root.addView(scroll)
        setContentView(root)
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

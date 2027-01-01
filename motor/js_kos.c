/* Runs a script file with whatever libjavascriptcoregtk-4.1 is found (LD_LIBRARY_PATH); print() collects text. js_kos FILE */
#include <jsc/jsc.h>
#include <stdio.h>
int main(int c, char **v)
{
	char *s = NULL; if (c < 2 || !g_file_get_contents(v[1], &s, NULL, NULL)) return 2;
	JSCContext *x = jsc_context_new(); jsc_context_evaluate(x, "var cikti='';function print(s){cikti+=s+'\\n'}", -1); jsc_context_evaluate(x, s, -1);
	JSCException *e = jsc_context_get_exception(x); if (e) printf("HATA %s\n", jsc_exception_get_message(e));
	printf("motor %u.%u.%u\n%s", jsc_get_major_version(), jsc_get_minor_version(), jsc_get_micro_version(), jsc_value_to_string(jsc_context_get_value(x, "cikti"))); return e != NULL;
}

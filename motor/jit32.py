#!/usr/bin/python3
"""WSL: let the 32-bit JIT be built again in WebKitGTK 2.54.5 (upstream forces it off). jit32.py SOURCE [dfg]"""
import sys
from pathlib import Path
s = Path(sys.argv[1]) / "Source"; dfg = "dfg" in sys.argv
def r(f, a, b):
    p = s / f; t = p.read_text()
    if b in t: return
    assert t.count(a) == 1, (f, a); p.write_text(t.replace(a, b))
r("WTF/wtf/PlatformEnable.h", "#if USE(JSVALUE32_64)\n#undef ENABLE_JIT\n#define ENABLE_JIT 0\n#endif", "#if USE(JSVALUE32_64) && !CPU(ARM_THUMB2)\n#undef ENABLE_JIT\n#define ENABLE_JIT 0\n#endif")
if dfg: r("WTF/wtf/PlatformEnable.h", "#undef ENABLE_DFG_JIT\n#define ENABLE_DFG_JIT 0\n", "#if !CPU(ARM_THUMB2)\n#undef ENABLE_DFG_JIT\n#define ENABLE_DFG_JIT 0\n#endif\n")
r("JavaScriptCore/runtime/Options.h", "static constexpr bool jitEnabledByDefault() { return isAddress64Bit(); }", "static constexpr bool jitEnabledByDefault() { return isAddress64Bit() || isARM_THUMB2(); }")
r("JavaScriptCore/runtime/JSCJSValue.h", "#include <cmath>\n#include <wtf/Forward.h>\n", "#include <cmath>\n#include <wtf/Atomics.h>\n#include <wtf/Forward.h>\n")
r("JavaScriptCore/bytecode/InlineCacheCompiler.h", '#include "AccessCase.h"\n#include "InlineCacheHandler.h"\n', '#include "AccessCase.h"\n#include "CCallHelpers.h"\n#include "InlineCacheHandler.h"\n')
def only64(f, start):    # the member function that begins with this text exists only for 64-bit values
    p = s / f; t = p.read_text(); i = t.index(start)
    if t[:i].endswith("#if USE(JSVALUE64)\n"): return
    e = t.index("\n    }\n", i) + 7; p.write_text(t[:i] + "#if USE(JSVALUE64)\n" + t[i:e] + "#endif\n" + t[e:])
only64("JavaScriptCore/jit/AssemblyHelpers.h", "    template<typename StructureType>\n    void emitAllocateJSBigInt64(")
J = "JavaScriptCore/"
# places that upstream stopped compiling for 32 bit; new 64-bit-only shortcuts fall back to the normal path
r(J + "runtime/ScriptExecutable.cpp", '#include "CodeBlock.h"\n', '#include "CodeBlock.h"\n#include "CompilationResult.h"\n')
for b in ("Zero", "NonZero"):
    r(J + "bytecode/InlineCacheCompiler.cpp", f"branchTest32(CCallHelpers::{b}, m_propertyCache.propertyPayloadGPR()", f"branchTest32(CCallHelpers::{b}, m_propertyCache.propertyGPR()")
r(J + "bytecode/Repatch.cpp", "if (baseCell->type() == ArrayType)\n                newCase = AccessCase::create(vm, codeBlock, AccessCase::ArrayLengthStore", "if (is64Bit() && baseCell->type() == ArrayType)\n                newCase = AccessCase::create(vm, codeBlock, AccessCase::ArrayLengthStore")
f = J + "bytecode/InlineCacheCompiler.cpp"; t = (s / f).read_text(); k = "    case AccessCase::ArrayLengthStore: {\n"; i = max(t.find(k + "        ASSERT(!acc"), t.find(k + "#if USE(JSVALUE64)\n")); assert i > 0; a = i + len("    case AccessCase::ArrayLengthStore: {\n")
if not t[a:].startswith("#if USE(JSVALUE64)"):
    e = t.index("\n    }\n", a) + 1
    (s / f).write_text(t[:a] + "#if USE(JSVALUE64)\n" + t[a:e] + "#else\n        RELEASE_ASSERT_NOT_REACHED(); // never created on 32 bit, see Repatch.cpp\n#endif\n" + t[e:])
D = J + "dfg/DFGSpeculativeJIT.cpp"
r(D, "        moveConditionally32(LessThan, tempGPR, TrustedImm32(0), TrustedImm32(0), tempGPR, tempGPR);\n", "        auto notNegative = branch32(GreaterThanOrEqual, tempGPR, TrustedImm32(0));\n        move(TrustedImm32(0), tempGPR);\n        notNegative.link(this);\n")
t = (s / D).read_text(); k = "    Vector<SilentRegisterSavePlan> savePlans;\n    silentSpillAllRegistersImpl(false, savePlans, leftTempGPR);\n    Label doneOperationCall = label();\n"
if "// 32 bit: plain call" not in t:
    i = t.rindex(k, 0, t.index("getCTIStub(stringEqualThunkGenerator)")); e = t.index("    });\n", i) + 8
    (s / D).write_text(t[:i] + "#if USE(JSVALUE64)\n" + t[i:e] + "#else // 32 bit: plain call, as in 2.52\n    addSlowPathGenerator(slowPathCall(slowCase, this, operationCompareStringEq, leftTempGPR, LinkableConstant::globalObject(*this, node), leftGPR, rightGPR));\n#endif\n" + t[e:])
for n in ("compileGetCellButterflySlot", "compilePutCellButterflySlot", "compileArraySortCompact"):
    t = (s / D).read_text(); h = f"void SpeculativeJIT::{n}(Node* node)\n"; i = t.index(h)
    if not t[:i].endswith("#if USE(JSVALUE64)\n"):
        e = t.index("\n}\n", i) + 3; (s / D).write_text(t[:i] + "#if USE(JSVALUE64)\n" + t[i:e] + "#endif\n" + t[e:])
r(J + "dfg/DFGSpeculativeJIT32_64.cpp", '#include "ArrayPrototype.h"\n', '#include "ArrayPrototype.h"\n#include "BaselineJITRegisters.h"\n')
r(J + "runtime/OptionsList.h", "v(Bool, useDFGJIT, is64Bit(),", "v(Bool, useDFGJIT, is64Bit() || isARM_THUMB2(),")
r(J + "runtime/OptionsList.h", "v(Bool, forceICFailure, is32Bit(),", "v(Bool, forceICFailure, is32Bit() && !isARM_THUMB2(),")
# the many-shapes getter cache is 64-bit only and never chosen on 32 bit (see tryFoldToMegamorphic): always "not found"
t = (s / f).read_text()
for a, b in (("            slowCases.append(jit.loadMegamorphicGetterSetter(", "slowCases"), ("    fallThrough.append(jit.loadMegamorphicGetterSetter(", "fallThrough")):
    i = t.index(a)
    if not t[:i].endswith("#if USE(JSVALUE64)\n"):
        e = t.index("\n", i) + 1; t = t[:i] + "#if USE(JSVALUE64)\n" + t[i:e] + f"#else\n        {b}.append(jit.jump());\n#endif\n" + t[e:]
(s / f).write_text(t)
g = "MacroAssemblerCodeRef<JITThunkPtrTag> getByIdGetterHandler(VM&) { return { }; }\n"
r(f, g, g + "MacroAssemblerCodeRef<JITThunkPtrTag> getByIdMegamorphicGetterHandler(VM&) { return { }; }\n")
# a[i] = v: on ARM the array profile and the cache handler shared r9. The profile moves to r10 (metadata register, reloaded
# after the call anyway) and the handler register may be pushed/popped as scratch, so a store still has two scratch registers.
B = J + "jit/BaselineJITRegisters.h"
r(B, "    static constexpr GPRReg profileGPR { preferredArgumentGPR<SlowOperation, 4>() };\n#if USE(JSVALUE64)\n    static constexpr auto scratchRegisters = allocatedScratchRegisters<GPRInfo, baseJSR, propertyJSR, valueJSR,",
     "#if USE(JSVALUE64)\n    static constexpr GPRReg profileGPR { preferredArgumentGPR<SlowOperation, 4>() };\n    static constexpr auto scratchRegisters = allocatedScratchRegisters<GPRInfo, baseJSR, propertyJSR, valueJSR,")
r(B, "#else\n    static constexpr auto scratchRegisters = allocatedScratchRegisters<GPRInfo, baseJSR, propertyJSR, valueJSR, propertyCacheGPR, profileGPR>;\n",
     "#else\n    static constexpr GPRReg profileGPR { GPRInfo::metadataTableRegister };\n    static constexpr auto scratchRegisters = allocatedScratchRegisters<GPRInfo, baseJSR, propertyJSR, valueJSR, propertyCacheGPR, profileGPR, GPRInfo::handlerGPR>;\n")
r(f, "    ScratchRegisterAllocator allocator(m_propertyCache.usedRegisters().toRegisterSet());\n    allocator.lock(m_propertyCache.baseRegs());\n",
     "    auto usedRegisters = m_propertyCache.usedRegisters().toRegisterSet();\n#if CPU(ARM_THUMB2)\n    if (useHandlerIC())\n        usedRegisters.add(GPRInfo::handlerGPR, IgnoreVectors);\n#endif\n    ScratchRegisterAllocator allocator(usedRegisters);\n    allocator.lock(m_propertyCache.baseRegs());\n")
r(f, "    if (useHandlerIC())\n        allocator.lock(GPRInfo::handlerGPR);\n", "#if !CPU(ARM_THUMB2)\n    if (useHandlerIC())\n        allocator.lock(GPRInfo::handlerGPR);\n#endif\n")
# DFG on 32 bit patches its caches in place (as 2.52 did); upstream removed the wiring together with the 32-bit JIT
C = J + "dfg/DFGJITCompiler.cpp"
r(C, "    m_jitCode->m_unlinkedPropertyInlineCaches = FixedVector<UnlinkedPropertyInlineCache>(m_unlinkedPropertyInlineCaches.size());\n",
  "#if USE(JSVALUE32_64)\n    auto finalizeInlineCaches = [&](auto& caches) {\n        for (auto& cache : caches)\n            cache.finalize(linkBuffer, linkBuffer);\n    };\n"
  + "".join(f"    finalizeInlineCaches({v});\n" for v in ("m_getByIds", "m_getByIdsWithThis", "m_getByVals", "m_getByValsWithThis", "m_putByIds", "m_putByVals", "m_delByIds", "m_delByVals", "m_inByIds", "m_inByVals", "m_instanceOfs", "m_privateBrandAccesses"))
  + "#else\n    m_jitCode->m_unlinkedPropertyInlineCaches = FixedVector<UnlinkedPropertyInlineCache>(m_unlinkedPropertyInlineCaches.size());\n")
r(C, "    ASSERT(m_jitCode->common.m_repatchingPropertyInlineCaches.isEmpty());\n", "    ASSERT(m_jitCode->common.m_repatchingPropertyInlineCaches.isEmpty());\n#endif\n")
r(C, "    unsigned index = m_unlinkedPropertyInlineCaches.size();\n    DFG::UnlinkedPropertyInlineCache* propertyCache = &m_unlinkedPropertyInlineCaches.alloc();\n    return std::tuple { propertyCache, PropertyInlineCacheIndex { index } };\n",
  "#if USE(JSVALUE64)\n    unsigned index = m_unlinkedPropertyInlineCaches.size();\n    DFG::UnlinkedPropertyInlineCache* propertyCache = &m_unlinkedPropertyInlineCaches.alloc();\n    return std::tuple { propertyCache, PropertyInlineCacheIndex { index } };\n#else\n    PropertyInlineCache* propertyCache = jitCode()->common.m_repatchingPropertyInlineCaches.add();\n    return std::tuple { propertyCache, PropertyInlineCacheIndex(0) };\n#endif\n")
# for-of over Map/Set: the new shortcut needs MapStorage, which has no 32-bit code; use the general path, as 2.52 did
I = J + "runtime/IteratorOperations.cpp"
for v, t in (("", "JSMap"), ("auto* mapIterator = ", "JSMapIterator"), ("", "JSSet"), ("auto* setIterator = ", "JSSetIterator")):
    c = f"dynamicDowncast<{t}>(iterable.asCell())"
    r(I, f"    if ({v}{c}) {{\n        if (!globalObject->", f"    if ({v}{'is64Bit() ? ' + c + ' : nullptr' if v else 'is64Bit() && ' + c}) {{\n        if (!globalObject->")
# Hardware video decoder (v4l2codecs): it refuses zero-copy output when no element downstream promises to read GstVideoMeta.
# WebKit's sink does read it, but the promise gets lost on the way; add it where the question leaves the decoder.
r("WebCore/platform/graphics/gstreamer/MediaPlayerPrivateGStreamer.cpp",
  '    if (startsWith(name.span(), "v4l2"_s))\n        m_videoDecoderPlatform = GstVideoDecoderPlatform::Video4Linux;\n',
  '''    if (startsWith(name.span(), "v4l2"_s)) {
        m_videoDecoderPlatform = GstVideoDecoderPlatform::Video4Linux;
        if (GRefPtr srcPad = adoptGRef(gst_element_get_static_pad(decoder, "src"))) {
            gst_pad_add_probe(srcPad.get(), static_cast<GstPadProbeType>(GST_PAD_PROBE_TYPE_QUERY_DOWNSTREAM | GST_PAD_PROBE_TYPE_PUSH), [](GstPad*, GstPadProbeInfo* info, gpointer) -> GstPadProbeReturn {
                auto* query = GST_PAD_PROBE_INFO_QUERY(info);
                if (GST_QUERY_TYPE(query) == GST_QUERY_ALLOCATION && !gst_query_find_allocation_meta(query, GST_VIDEO_META_API_TYPE, nullptr))
                    gst_query_add_allocation_meta(query, GST_VIDEO_META_API_TYPE, nullptr);
                return GST_PAD_PROBE_OK;
            }, nullptr, nullptr);
        }
    }
''')

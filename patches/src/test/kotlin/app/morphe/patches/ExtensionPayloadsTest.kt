/*
 * Copyright (C) 2026 hxreborn
 * SPDX-License-Identifier: GPL-3.0-only
 */
package app.morphe.patches

import com.android.tools.smali.dexlib2.immutable.ImmutableClassDef
import com.android.tools.smali.dexlib2.iface.reference.MethodReference
import com.android.tools.smali.dexlib2.util.MethodUtil
import app.morphe.patches.shared.misc.pairip.conditionalSharedPairipExtensionPatch
import java.io.File
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertTrue

internal class ExtensionPayloadsTest {
    private val dexMagic = "dex\n".toByteArray(Charsets.ISO_8859_1).toList()

    private val forbiddenPrefixes = listOf("Lkotlin/", "Lorg/jetbrains/", "Lorg/intellij/")

    @Test
    fun `every payload is a raw dex`() {
        assertTrue(ExtensionPayloads.resourceNames.isNotEmpty())
        val notDex = ExtensionPayloads.resourceNames.filter {
            ExtensionPayloads.bytes(it).take(dexMagic.size) != dexMagic
        }

        assertEquals(emptyList(), notDex)
    }

    @Test
    fun `no class is defined in two payloads`() {
        val owners = ExtensionPayloads.resourceNames
            .flatMap { name -> ExtensionPayloads.classes(name).map { it.type to name } }
            .groupBy({ it.first }, { it.second })
            .filterValues { it.size > 1 }

        assertEquals(emptyMap(), owners)
    }

    private val restoredKotlinPrefix = "extensions/hxreborn/kotlin-"

    private val restoredKotlinTypes = mapOf(
        "extensions/hxreborn/kotlin-uuid.mpe" to setOf("Lkotlin/uuid/Uuid;", "Lkotlin/uuid/Uuid\$Companion;", "Lkotlin/uuid/UuidSerialized;"),
    )

    @Test
    fun `only the Catzy restore payload defines Kotlin classes and it holds the types Catzy references`() {
        val kotlinPayloads = ExtensionPayloads.resourceNames.filter { it.startsWith(restoredKotlinPrefix) }
        val foreign = kotlinPayloads.flatMap { name ->
            ExtensionPayloads.classes(name).filter { !it.type.startsWith("Lkotlin/") && !it.type.endsWith("/R;") }
                .map { "$name defines ${it.type}" }
        }
        val missing = restoredKotlinTypes.flatMap { (name, types) ->
            types.filter { type -> ExtensionPayloads.classes(name).none { it.type == type } }.map { "$name lacks $it" }
        }

        assertEquals(emptyList(), foreign)
        assertEquals(emptyList(), missing)
        assertEquals(restoredKotlinTypes.keys, kotlinPayloads.toSet())
    }

    private val uuidSerializationMethods = mapOf(
        "Lkotlin/uuid/Uuid;" to setOf("writeReplace()Ljava/lang/Object;", "readObject(Ljava/io/ObjectInputStream;)V"),
        "Lkotlin/uuid/UuidSerialized;" to setOf(
            "<init>()V",
            "writeExternal(Ljava/io/ObjectOutput;)V",
            "readExternal(Ljava/io/ObjectInput;)V",
            "readResolve()Ljava/lang/Object;",
        ),
    )

    @Test
    fun `Catzy UUID payload keeps the stdlib Java serialization members`() {
        val classes = ExtensionPayloads.classes("extensions/hxreborn/kotlin-uuid.mpe").associateBy { it.type }
        val missingMethods = uuidSerializationMethods.flatMap { (type, methods) ->
            methods - ExtensionPayloads.methodsByClass[type].orEmpty()
        }
        val serialVersionUid = classes["Lkotlin/uuid/UuidSerialized;"]?.staticFields?.map { it.name }.orEmpty()

        assertEquals(emptyList(), missingMethods)
        assertEquals(listOf("Ljava/io/Serializable;"), classes["Lkotlin/uuid/Uuid;"]?.interfaces?.filter { it.startsWith("Ljava/io/") })
        assertEquals(listOf("Ljava/io/Externalizable;"), classes["Lkotlin/uuid/UuidSerialized;"]?.interfaces)
        assertTrue("serialVersionUID" in serialVersionUid, "UuidSerialized lacks serialVersionUID")
    }

    @Test
    fun `every payload loader has a patch that depends on it unless the nested DEX reads the payload`() {
        val declared = BundlePatches.declared
        val loaders = declared.flatMap { entry ->
            BundlePatches.payloadsLoadedDirectlyBy(entry.patch).map { it to entry.patch }
        }
        val dependedOn = declared.flatMap { entry -> entry.patch.dependencies }.toSet()
        val orphans = loaders.filter { (resource, patch) ->
            patch.name == null && patch !in dependedOn
        }.map { it.first }

        assertEquals(emptyList(), orphans)
    }

    @Test
    fun `no payload defines Kotlin or annotation classes`() {
        val definitions = ExtensionPayloads.resourceNames.filterNot { it.startsWith(restoredKotlinPrefix) }.flatMap { name ->
            ExtensionPayloads.classes(name)
                .filter { classDef -> forbiddenPrefixes.any(classDef.type::startsWith) }
                .map { "$name defines ${it.type}" }
        }

        assertEquals(emptyList(), definitions)
    }

    private val moduleResources: Map<String, String> by lazy {
        File("../extensions").listFiles().orEmpty().filter { it.isDirectory }.flatMap { module ->
            module.listFiles().orEmpty().filter {
                it.resolve("classes.list").isFile || it.resolve("payload-options.gradle.kts").isFile
            }.map { group ->
                "${module.name}/${group.name}" to "extensions/hxreborn/${module.name}-${group.name}.mpe"
            }
        }.toMap()
    }

    @Test
    fun `every exporting module has exactly one resource and every resource one module`() {
        val modulesByResource = moduleResources.entries.groupBy({ it.value }, { it.key })

        assertEquals(emptyMap(), modulesByResource.filterValues { it.size > 1 })
        assertEquals(modulesByResource.keys, ExtensionPayloads.resourceNames.toSet() - ExtensionPayloads.separatelyBuiltResources)
    }

    @Test
    fun `every resource has exactly one loader patch`() {
        val loadersByResource = BundlePatches.declared
            .flatMap { declared ->
                BundlePatches.payloadsLoadedDirectlyBy(declared.patch)
                    .map { it to declared.patch }
            }
            .groupBy({ it.first }, { it.second })
            .mapValues { (_, patches) -> patches.toSet().size }

        assertEquals(ExtensionPayloads.resourceNames.associateWith { 1 }, loadersByResource)
    }

    private val syntheticSuffix = Regex("""(?:-IA|[$]-CC|[$][$]ExternalSynthetic.*)$""")

    @Test
    fun `every payload dex holds exactly the classes its list names`() {
        val problems = mutableListOf<String>()
        for ((directory, resource) in moduleResources) {
            val classList = File("../extensions/$directory/classes.list")
            if (!classList.isFile) continue
            val removedList = File("../extensions/$directory/removed.list")
            val removed = if (removedList.isFile) removedList.readLines().filter { it.isNotBlank() }.toSet() else emptySet()
            val listed = classList.readLines().filter { it.isNotBlank() && it !in removed }.toSet()
            val packaged = ExtensionPayloads.classes(resource)
                .map { it.type.removePrefix("L").removeSuffix(";").replace(syntheticSuffix, "") }
                .filterNot { it.endsWith("/R") }
                .toSet()
            if (packaged != listed) {
                problems += "$resource: listed but not packaged ${listed - packaged}, packaged but not listed ${packaged - listed}"
            }
        }

        assertEquals(emptyList(), problems)
        assertTrue(moduleResources.size > 50)
    }

    private val extensionTypePrefixes = listOf("Lapp/hxreborn/extension/", "Lapp/morphe/extension/")

    private val pairipMethodsAreUsed = Class.forName("app.morphe.patches.shared.misc.pairip.RemovePairipVirtualizationPatchKt")
        .getDeclaredField("pairipMethodsAreUsed")
        .apply { isAccessible = true }

    private fun <T> withPairipMethodsUsed(used: Boolean, block: () -> T): T {
        val original = pairipMethodsAreUsed.getBoolean(null)
        pairipMethodsAreUsed.setBoolean(null, used)
        try {
            return block()
        } finally {
            pairipMethodsAreUsed.setBoolean(null, original)
        }
    }

    private fun unresolvedExtensionReferences(): List<String> {
        val definedByPayload = ExtensionPayloads.resourceNames.associateWith { name ->
            ExtensionPayloads.classes(name).map { it.type }.toSet()
        }
        return BundlePatches.declared.filter { it.patch.name != null }.flatMap { declared ->
            val loaded = BundlePatches.payloadsLoadedBy(declared.patch)
            val defined = loaded.flatMap { definedByPayload.getValue(it) }.toSet()
            loaded.flatMap { payload ->
                ExtensionPayloads.referencedTypes(payload)
                    .filter { type -> extensionTypePrefixes.any(type::startsWith) && type !in defined }
                    .map { type -> "${declared.className}#${declared.field} loads $payload, which references $type" }
            }
        }.distinct()
    }

    @Test
    fun `every payload a patch loads finds the extension classes it references in that patch's payloads`() {
        val selectablePatchesLoadingPayloads = BundlePatches.declared
            .count { it.patch.name != null && BundlePatches.payloadsLoadedBy(it.patch).isNotEmpty() }

        assertEquals(emptyList(), withPairipMethodsUsed(true, ::unresolvedExtensionReferences))
        assertEquals(emptyList(), withPairipMethodsUsed(false, ::unresolvedExtensionReferences))
        assertTrue(selectablePatchesLoadingPayloads >= 5, "only $selectablePatchesLoadingPayloads patches load a payload")
    }

    private fun unresolvedExtensionMembers(): List<String> {
        val classesByPayload = ExtensionPayloads.resourceNames.associateWith { ExtensionPayloads.classes(it) }
        return BundlePatches.declared.filter { it.patch.name != null }.flatMap { declared ->
            val loaded = BundlePatches.payloadsLoadedBy(declared.patch)
            val defined = loaded.flatMap { classesByPayload.getValue(it) }.associateBy { it.type }
            loaded.flatMap { payload ->
                ExtensionPayloads.unresolvedMembers(ExtensionPayloads.memberReferences(payload), defined)
                    .map { "${declared.className}#${declared.field} loads $payload, which references missing $it" }
            }
        }.distinct()
    }

    @Test
    fun `every member a loaded payload references exists in that patch's payloads`() {
        assertEquals(emptyList(), withPairipMethodsUsed(true, ::unresolvedExtensionMembers))
        assertEquals(emptyList(), withPairipMethodsUsed(false, ::unresolvedExtensionMembers))
    }

    @Test
    fun `pairip payload loads only while the app calls pairip methods`() {
        val patch = conditionalSharedPairipExtensionPatch

        assertEquals(setOf("extensions/hxreborn/shared-pairip.mpe"), withPairipMethodsUsed(true) { BundlePatches.payloadsLoadedDirectlyBy(patch) })
        assertEquals(emptySet(), withPairipMethodsUsed(false) { BundlePatches.payloadsLoadedDirectlyBy(patch) })
    }
}

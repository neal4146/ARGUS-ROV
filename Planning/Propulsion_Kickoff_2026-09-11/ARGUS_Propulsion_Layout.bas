Attribute VB_Name = "ARGUS_Propulsion_Layout"
Option Explicit

' ARGUS layout generator v1.0, 2026-09-11. Target: desktop SOLIDWORKS 2023+ VBA.
' References: SOLIDWORKS type library and SOLIDWORKS constant type library.
' Inserts existing files. Never saves or modifies the source part documents.
' No native CAD binary is supplied with this source module.
'
' ================= ALL PATHS AND USER PARAMETERS =================
Private Const PROJECT_ROOT As String = "C:\Users\Acer\Desktop\ARGUS_ROV\"
Private Const THRUSTER_FILE As String = "T200-ASM-CCW-THRUSTER-R1.SLDPRT"
Private Const TUBE_FILE As String = "PressureHousing_Tube.SLDPRT"
Private Const FRAME_FILE As String = "Frame.SLDPRT"
' Existing inventory, not inserted because assembled datums/positions are unspecified:
Private Const ENDCAP_FILE As String = "PressureHousing_EndCap.SLDPRT"
Private Const FOAM_FILE As String = "BuoyancyFoam.SLDPRT"
Private Const BALLAST_FILE As String = "Ballast.SLDPRT"
Private Const OUTPUT_FOLDER As String = "Planning\Propulsion_Kickoff_2026-09-11\"
Private Const ASSEMBLY_TEMPLATE As String = ""  'Empty: use configured default .asmdot.
Private Const SAVE_ASSEMBLY As Boolean = True
Private Const INCLUDE_FRAME As Boolean = True
Private Const FOUR_THRUSTER_VARIANT As Boolean = False  'ONE-LINE variant switch.
Private Const DRAW_THRUST_ARROWS As Boolean = True

' Millimetres and degrees here; conversion happens only in Mm() and Radians().
Private Const THRUSTER_X As Double = 200
Private Const THRUSTER_Y As Double = 160
Private Const VERT_Y As Double = 110
Private Const VECTOR_ANGLE_DEG As Double = 45
Private Const HORIZONTAL_Z As Double = 0
Private Const VERTICAL_X As Double = 0
Private Const VERTICAL_Z As Double = 0
Private Const FOUR_HORIZONTAL_X As Double = -THRUSTER_X
Private Const FOUR_HORIZONTAL_Y As Double = THRUSTER_Y
Private Const TUBE_X As Double = 0
Private Const TUBE_Y As Double = 0
Private Const TUBE_Z As Double = 0
Private Const FRAME_X As Double = 0
Private Const FRAME_Y As Double = 0
Private Const FRAME_Z As Double = 0
Private Const ARROW_LENGTH As Double = 90
Private Const ARROW_HEAD_LENGTH As Double = 15
Private Const ARROW_HEAD_HALF_WIDTH As Double = 7
Private Const CHECK_POSITION_TOL_MM As Double = 0.01
Private Const CHECK_VECTOR_TOL As Double = 0.000001

' SOURCE PART DATUM CALIBRATION -- ASSUMED, NOT MEASURED IN THIS ENVIRONMENT.
' These are coordinates in each original .SLDPRT, NOT vehicle coordinates.
' THRUST is the vehicle FORCE direction at manufacturer-forward thrust.
' It is NOT necessarily the nose, exhaust, propeller spin, or native part +Z.
' Run InspectSourceParts and inspect the real part before manufacturing release.
' Reference point: selected point on duct axis, nominally its axial centre.
Private Const SOURCE_THRUST_X As Double = 0
Private Const SOURCE_THRUST_Y As Double = 0
Private Const SOURCE_THRUST_Z As Double = 1
' Secondary vector clocks the mounting foot/cable about the thrust axis.
Private Const SOURCE_THRUSTER_UP_X As Double = 0
Private Const SOURCE_THRUSTER_UP_Y As Double = 1
Private Const SOURCE_THRUSTER_UP_Z As Double = 0
Private Const SOURCE_THRUSTER_REF_X As Double = 0
Private Const SOURCE_THRUSTER_REF_Y As Double = 0
Private Const SOURCE_THRUSTER_REF_Z As Double = 0
Private Const SOURCE_TUBE_AXIS_X As Double = 0
Private Const SOURCE_TUBE_AXIS_Y As Double = 0
Private Const SOURCE_TUBE_AXIS_Z As Double = 1
Private Const SOURCE_TUBE_UP_X As Double = 0
Private Const SOURCE_TUBE_UP_Y As Double = 1
Private Const SOURCE_TUBE_UP_Z As Double = 0
Private Const SOURCE_TUBE_REF_X As Double = 0
Private Const SOURCE_TUBE_REF_Y As Double = 0
Private Const SOURCE_TUBE_REF_Z As Double = 0
' Legacy frame assumed centred and already X-forward/Y-port/Z-up.
Private Const SOURCE_FRAME_AXIS_X As Double = 1
Private Const SOURCE_FRAME_AXIS_Y As Double = 0
Private Const SOURCE_FRAME_AXIS_Z As Double = 0
Private Const SOURCE_FRAME_UP_X As Double = 0
Private Const SOURCE_FRAME_UP_Y As Double = 0
Private Const SOURCE_FRAME_UP_Z As Double = 1
Private Const SOURCE_FRAME_REF_X As Double = 0
Private Const SOURCE_FRAME_REF_Y As Double = 0
Private Const SOURCE_FRAME_REF_Z As Double = 0
' ================= END USER PARAMETERS =================

Private swApp As SldWorks.SldWorks
Private model As SldWorks.ModelDoc2
Private assembly As SldWorks.AssemblyDoc
Private mathUtil As SldWorks.MathUtility
Private placed As Collection
Private identifiers As Collection
Private targets As Collection
Private vectors As Collection
Private refs As Collection
Private axes As Collection

Public Sub main()
    On Error GoTo Failed
    Dim template As String, outputPath As String, stage As String
    Dim saved As Boolean, errors As Long, warnings As Long, i As Long
    Dim c As Double, s As Double
    Dim srcAxis As Variant, srcUp As Variant, srcRef As Variant
    Dim partDoc As SldWorks.ModelDoc2
    stage = "connect to SOLIDWORKS"
    Set swApp = Application.SldWorks
    Set mathUtil = swApp.GetMathUtility
    Debug.Print "ARGUS v1.0 | SOLIDWORKS revision " & swApp.RevisionNumber
    Debug.Print "DISPLAY: x forward, y starboard, z up (left-handed labels)."
    Debug.Print "CAD: X forward, Y PORT, Z up (right-handed). CAD Y = -display y."
    Debug.Print "SOURCE DATUM/AXIS CONSTANTS ARE ASSUMED. Numerical agreement does not certify part orientation."
    If THRUSTER_X <= 0 Or THRUSTER_Y <= 0 Or VERT_Y <= 0 Then Err.Raise vbObjectError + 1, , "Thruster spacings must be positive mm."
    If VECTOR_ANGLE_DEG <= 0 Or VECTOR_ANGLE_DEG >= 90 Then Err.Raise vbObjectError + 2, , "Use a vector angle between 0 and 90 degrees."
    stage = "preload source parts"
    Set partDoc = LoadPart(THRUSTER_FILE)
    PrintPartDiagnostics partDoc, "T200 source"
    Set partDoc = LoadPart(TUBE_FILE)
    PrintPartDiagnostics partDoc, "Tube source"
    If INCLUDE_FRAME Then Set partDoc = LoadPart(FRAME_FILE)
    stage = "create new assembly from template"
    template = ASSEMBLY_TEMPLATE
    If Len(template) = 0 Then template = swApp.GetUserPreferenceStringValue(swDefaultTemplateAssembly)
    If Len(template) = 0 Then Err.Raise vbObjectError + 3, , "Set a default assembly template in Options > Default Templates, or ASSEMBLY_TEMPLATE."
    If Len(Dir$(template)) = 0 Then Err.Raise vbObjectError + 4, , "Assembly template does not exist: " & template
    Set model = swApp.NewDocument(template, 0, 0#, 0#)
    'NewDocument avoids obsolete NewAssembly; desktop API, not Connected OpenDoc7.
    If model Is Nothing Then Err.Raise vbObjectError + 5, , "NewDocument returned Nothing. Check assembly template."
    If model.GetType <> swDocASSEMBLY Then Err.Raise vbObjectError + 6, , "Template did not create an assembly."
    Set assembly = model
    Set placed = New Collection: Set identifiers = New Collection
    Set targets = New Collection: Set vectors = New Collection
    Set refs = New Collection: Set axes = New Collection
    c = Cos(Radians(VECTOR_ANGLE_DEG)): s = Sin(Radians(VECTOR_ANGLE_DEG))

    stage = "insert existing pressure tube"
    srcAxis = V(SOURCE_TUBE_AXIS_X, SOURCE_TUBE_AXIS_Y, SOURCE_TUBE_AXIS_Z)
    srcUp = V(SOURCE_TUBE_UP_X, SOURCE_TUBE_UP_Y, SOURCE_TUBE_UP_Z)
    srcRef = V(Mm(SOURCE_TUBE_REF_X), Mm(SOURCE_TUBE_REF_Y), Mm(SOURCE_TUBE_REF_Z))
    PlacePart "Tube", TUBE_FILE, DisplayPoint(TUBE_X, TUBE_Y, TUBE_Z), V(1, 0, 0), V(0, 0, 1), srcAxis, srcUp, srcRef
    If INCLUDE_FRAME Then
        stage = "insert existing legacy frame"
        srcAxis = V(SOURCE_FRAME_AXIS_X, SOURCE_FRAME_AXIS_Y, SOURCE_FRAME_AXIS_Z)
        srcUp = V(SOURCE_FRAME_UP_X, SOURCE_FRAME_UP_Y, SOURCE_FRAME_UP_Z)
        srcRef = V(Mm(SOURCE_FRAME_REF_X), Mm(SOURCE_FRAME_REF_Y), Mm(SOURCE_FRAME_REF_Z))
        PlacePart "Frame_legacy_unverified", FRAME_FILE, DisplayPoint(FRAME_X, FRAME_Y, FRAME_Z), V(1, 0, 0), V(0, 0, 1), srcAxis, srcUp, srcRef
    End If

    stage = "insert thrusters"
    If FOUR_THRUSTER_VARIANT Then
        'Correct fallback: two parallel horizontals, NOT two remaining diagonal motors.
        PlaceThruster "H_Port", FOUR_HORIZONTAL_X, -FOUR_HORIZONTAL_Y, HORIZONTAL_Z, 1, 0, 0
        PlaceThruster "H_Starboard", FOUR_HORIZONTAL_X, FOUR_HORIZONTAL_Y, HORIZONTAL_Z, 1, 0, 0
    Else
        PlaceThruster "M1", THRUSTER_X, -THRUSTER_Y, HORIZONTAL_Z, c, s, 0
        PlaceThruster "M2", THRUSTER_X, THRUSTER_Y, HORIZONTAL_Z, c, -s, 0
        PlaceThruster "M3", -THRUSTER_X, -THRUSTER_Y, HORIZONTAL_Z, c, -s, 0
        PlaceThruster "M4", -THRUSTER_X, THRUSTER_Y, HORIZONTAL_Z, c, s, 0
    End If
    PlaceThruster "M5", VERTICAL_X, -VERT_Y, VERTICAL_Z, 0, 0, 1
    PlaceThruster "M6", VERTICAL_X, VERT_Y, VERTICAL_Z, 0, 0, 1

    stage = "rebuild and verify final component transforms"
    model.ForceRebuild3 False
    For i = 1 To placed.Count
        VerifyPlacement placed(i), CStr(identifiers(i)), targets(i), vectors(i), refs(i), axes(i)
    Next i
    If DRAW_THRUST_ARROWS Then
        stage = "draw assembly thrust arrows"
        DrawArrows
    End If
    model.ForceRebuild3 False
    model.ShowNamedView2 "", swIsometricView
    model.ViewZoomtofit2
    stage = "save generated assembly"
    If SAVE_ASSEMBLY Then
        outputPath = UniqueAssemblyPath()
        'SaveAs version 0 = current release; silent flag suppresses save dialogs.
        'Only the new assembly is saved; linked source part files remain as supplied.
        saved = model.Extension.SaveAs(outputPath, 0, swSaveAsOptions_Silent, Nothing, errors, warnings)
        If Not saved Or errors <> 0 Then Err.Raise vbObjectError + 7, , "Assembly SaveAs failed, errors=" & errors & ", warnings=" & warnings
        Debug.Print "Saved " & outputPath & " | save warnings=" & warnings
    End If
    Debug.Print "COMPLETE: " & placed.Count & " components fixed. Verify physical datums, force sign, cable clocking and interference before release."
    Exit Sub
Failed:
    Debug.Print "FAILED during " & stage & ": " & Err.Number & " | " & Err.Description
    MsgBox "ARGUS failed during " & stage & vbCrLf & Err.Description & vbCrLf & "Partial assembly remains open; source parts were not saved.", vbExclamation
End Sub

Private Function LoadPart(ByVal filename As String) As SldWorks.ModelDoc2
    Dim path As String, errors As Long, warnings As Long
    Dim doc As SldWorks.ModelDoc2
    path = PROJECT_ROOT & filename
    If Len(Dir$(path)) = 0 Then Err.Raise vbObjectError + 10, , "Missing part: " & path
    Set doc = swApp.GetOpenDocumentByName(path)
    If doc Is Nothing Then
        Set doc = swApp.OpenDoc6(path, swDocPART, swOpenDocOptions_Silent Or swOpenDocOptions_ReadOnly, "", errors, warnings)
    End If
    If doc Is Nothing Then Err.Raise vbObjectError + 11, , "OpenDoc6 failed: " & path & ", errors=" & errors
    If doc.GetType <> swDocPART Then Err.Raise vbObjectError + 12, , "Expected a part document: " & path
    Debug.Print "Loaded " & filename & " | warnings=" & warnings
    Set LoadPart = doc
End Function

Private Sub PlaceThruster(ByVal label As String, ByVal x As Double, ByVal y As Double, ByVal z As Double, ByVal ux As Double, ByVal uy As Double, ByVal uz As Double)
    Dim srcAxis As Variant, srcUp As Variant, srcRef As Variant, targetUp As Variant
    srcAxis = V(SOURCE_THRUST_X, SOURCE_THRUST_Y, SOURCE_THRUST_Z)
    srcUp = V(SOURCE_THRUSTER_UP_X, SOURCE_THRUSTER_UP_Y, SOURCE_THRUSTER_UP_Z)
    srcRef = V(Mm(SOURCE_THRUSTER_REF_X), Mm(SOURCE_THRUSTER_REF_Y), Mm(SOURCE_THRUSTER_REF_Z))
    targetUp = V(0, 0, 1)
    If Abs(uz) > 0.9 Then targetUp = V(1, 0, 0)  'Vertical cable/mount clocking datum points forward.
    PlacePart label, THRUSTER_FILE, DisplayPoint(x, y, z), V(ux, -uy, uz), targetUp, srcAxis, srcUp, srcRef
End Sub

Private Sub PlacePart(ByVal label As String, ByVal filename As String, ByVal target As Variant, ByVal direction As Variant, ByVal targetUp As Variant, ByVal sourceAxis As Variant, ByVal sourceUp As Variant, ByVal sourceRef As Variant)
    Dim comp As SldWorks.Component2, transform As SldWorks.MathTransform
    Dim selected As Boolean
    'AddComponent5 since 2010: explicit current-configuration option, source preloaded.
    Set comp = assembly.AddComponent5(PROJECT_ROOT & filename, swAddComponentConfigOptions_CurrentSelectedConfig, "", False, "", 0#, 0#, 0#)
    'For pre-2010 releases, AddComponent4(path, "", 0#, 0#, 0#) is the older alternative.
    If comp Is Nothing Then Err.Raise vbObjectError + 20, , "AddComponent5 failed for " & filename & "; source must be loaded and assembly active."
    model.ClearSelection2 True
    selected = comp.Select4(False, Nothing, False)
    If Not selected Then Err.Raise vbObjectError + 21, , "Could not select " & label
    'SOLIDWORKS may auto-fix the first inserted component. Float it before placement.
    If comp.IsFixed Then assembly.UnfixComponent
    Set transform = PlacementTransform(sourceAxis, sourceUp, sourceRef, target, direction, targetUp)
    Set comp.Transform2 = transform
    model.ForceRebuild3 False
    model.ClearSelection2 True
    selected = comp.Select4(False, Nothing, False)
    If Not selected Then Err.Raise vbObjectError + 22, , "Could not reselect " & label
    assembly.FixComponent
    model.ClearSelection2 True
    If Not comp.IsFixed Then Err.Raise vbObjectError + 23, , "FixComponent failed for " & label
    placed.Add comp: identifiers.Add label
    targets.Add target: vectors.Add Unit(direction)
    refs.Add sourceRef: axes.Add Unit(sourceAxis)
    Debug.Print label & " -> " & comp.Name2
End Sub

Private Function PlacementTransform(ByVal sourceAxis As Variant, ByVal sourceUp As Variant, ByVal sourceRef As Variant, ByVal target As Variant, ByVal direction As Variant, ByVal targetUp As Variant) As SldWorks.MathTransform
    Dim a As Variant, b As Variant, c As Variant, u As Variant, v2 As Variant, w As Variant
    Dim rx As Variant, ry As Variant, rz As Variant, t As Variant
    Dim data(0 To 15) As Double, packed As Variant
    a = Unit(sourceAxis): b = Perpendicular(sourceUp, a): c = Cross(a, b)
    u = Unit(direction): v2 = Perpendicular(targetUp, u): w = Cross(u, v2)
    'Images of the SOURCE local X/Y/Z basis in right-handed assembly coordinates.
    rx = Add(Add(Scale(u, a(0)), Scale(v2, b(0))), Scale(w, c(0)))
    ry = Add(Add(Scale(u, a(1)), Scale(v2, b(1))), Scale(w, c(1)))
    rz = Add(Add(Scale(u, a(2)), Scale(v2, b(2))), Scale(w, c(2)))
    'Translation is target - R*source_reference, NOT merely the target coordinate.
    t = Subtract(target, Add(Add(Scale(rx, sourceRef(0)), Scale(ry, sourceRef(1))), Scale(rz, sourceRef(2))))
    'SOLIDWORKS row-vector convention: source point p -> p * rotation + translation.
    data(0) = rx(0)   'local X -> assembly X
    data(1) = rx(1)   'local X -> assembly Y
    data(2) = rx(2)   'local X -> assembly Z
    data(3) = ry(0)   'local Y -> assembly X
    data(4) = ry(1)   'local Y -> assembly Y
    data(5) = ry(2)   'local Y -> assembly Z
    data(6) = rz(0)   'local Z -> assembly X
    data(7) = rz(1)   'local Z -> assembly Y
    data(8) = rz(2)   'local Z -> assembly Z
    data(9) = t(0)   'translation X, METRES
    data(10) = t(1)  'translation Y, METRES
    data(11) = t(2)  'translation Z, METRES
    data(12) = 1#    'scale, dimensionless; never mirror to fix coordinate handedness
    data(13) = 0#    'unused
    data(14) = 0#    'unused
    data(15) = 0#    'unused
    packed = data
    Set PlacementTransform = mathUtil.CreateTransform(packed)
    If PlacementTransform Is Nothing Then Err.Raise vbObjectError + 30, , "CreateTransform returned Nothing."
End Function

Private Sub VerifyPlacement(ByVal comp As SldWorks.Component2, ByVal label As String, ByVal target As Variant, ByVal direction As Variant, ByVal sourceRef As Variant, ByVal sourceAxis As Variant)
    Dim transform As SldWorks.MathTransform, point As SldWorks.MathPoint, axis As SldWorks.MathVector
    Dim p As Variant, u As Variant
    Set transform = comp.Transform2
    If transform Is Nothing Then Err.Raise vbObjectError + 31, , "No actual transform for " & label
    Set point = mathUtil.CreatePoint(sourceRef)
    Set point = point.MultiplyTransform(transform)
    Set axis = mathUtil.CreateVector(sourceAxis)
    Set axis = axis.MultiplyTransform(transform)
    p = point.ArrayData: u = Unit(axis.ArrayData)
    If Norm(Subtract(p, target)) > Mm(CHECK_POSITION_TOL_MM) Then Err.Raise vbObjectError + 32, , label & " read-back position failed tolerance."
    If Norm(Subtract(u, direction)) > CHECK_VECTOR_TOL Then Err.Raise vbObjectError + 33, , label & " read-back axis failed tolerance."
    If Not comp.IsFixed Then Err.Raise vbObjectError + 34, , label & " is floating."
    Debug.Print label & " | display r_mm=" & Triple(V(p(0) * 1000#, -p(1) * 1000#, p(2) * 1000#)) & " | display unit_force=" & Triple(V(u(0), -u(1), u(2))) & " | fixed=True"
End Sub

Private Sub DrawArrows()
    Dim i As Long, start As Variant, direction As Variant, tip As Variant, side As Variant, base As Variant
    Dim segment As SldWorks.SketchSegment, sketch As SldWorks.Sketch
    Dim feature As SldWorks.Feature
    model.ClearSelection2 True
    model.SketchManager.Insert3DSketch True
    Set sketch = model.GetActiveSketch2
    For i = 1 To placed.Count
        If Left$(CStr(identifiers(i)), 1) = "M" Or Left$(CStr(identifiers(i)), 2) = "H_" Then
            start = targets(i): direction = vectors(i)
            side = V(0, 0, 1)
            If Abs(direction(2)) > 0.9 Then side = V(1, 0, 0)
            side = Perpendicular(side, direction)
            tip = Add(start, Scale(direction, Mm(ARROW_LENGTH)))
            base = Subtract(tip, Scale(direction, Mm(ARROW_HEAD_LENGTH)))
            MakeLine start, tip
            MakeLine tip, Add(base, Scale(side, Mm(ARROW_HEAD_HALF_WIDTH)))
            MakeLine tip, Subtract(base, Scale(side, Mm(ARROW_HEAD_HALF_WIDTH)))
        End If
    Next i
    model.SketchManager.Insert3DSketch True
    If Not sketch Is Nothing Then
        Set feature = sketch.GetFeature
        feature.Name = "ARGUS_Force_Directions_ASSUMED_SOURCE_DATUM"
    End If
End Sub

Private Sub MakeLine(ByVal a As Variant, ByVal b As Variant)
    Dim segment As SldWorks.SketchSegment
    Set segment = model.SketchManager.CreateLine(a(0), a(1), a(2), b(0), b(1), b(2))
    If segment Is Nothing Then Err.Raise vbObjectError + 40, , "Assembly arrow sketch line failed."
End Sub

Public Sub InspectSourceParts()
    'Independent read-only entry point; does not build an assembly or change parts.
    On Error GoTo Failed
    Dim doc As SldWorks.ModelDoc2
    Set swApp = Application.SldWorks
    Set doc = LoadPart(THRUSTER_FILE): PrintPartDiagnostics doc, THRUSTER_FILE
    Set doc = LoadPart(TUBE_FILE): PrintPartDiagnostics doc, TUBE_FILE
    Set doc = LoadPart(FRAME_FILE): PrintPartDiagnostics doc, FRAME_FILE
    Exit Sub
Failed:
    Debug.Print "Source inspection failed: " & Err.Description
End Sub

Private Sub PrintPartDiagnostics(ByVal doc As SldWorks.ModelDoc2, ByVal label As String)
    Dim part As SldWorks.PartDoc, bodies As Variant, faces As Variant, box As Variant, params As Variant
    Dim body As SldWorks.Body2, face As SldWorks.Face2, surface As SldWorks.Surface
    Dim i As Long, j As Long, largestArea As Double, largest As Variant
    Set part = doc
    box = part.GetPartBox(True)
    If Not IsEmpty(box) Then Debug.Print label & " source bbox_mm: " & Triple(V(box(0) * 1000#, box(1) * 1000#, box(2) * 1000#)) & " to " & Triple(V(box(3) * 1000#, box(4) * 1000#, box(5) * 1000#))
    bodies = part.GetBodies2(swSolidBody, False)
    If IsEmpty(bodies) Then Exit Sub
    For i = LBound(bodies) To UBound(bodies)
        Set body = bodies(i): faces = body.GetFaces
        If Not IsEmpty(faces) Then
            For j = LBound(faces) To UBound(faces)
                Set face = faces(j): Set surface = face.GetSurface
                If surface.IsCylinder Then
                    If face.GetArea > largestArea Then
                        largestArea = face.GetArea
                        largest = surface.CylinderParams
                    End If
                End If
            Next j
        End If
    Next i
    If Not IsEmpty(largest) Then
        Debug.Print label & " largest cylindrical face: axis point_mm=" & Triple(V(largest(0) * 1000#, largest(1) * 1000#, largest(2) * 1000#)) & " axis=" & Triple(V(largest(3), largest(4), largest(5))) & " radius_mm=" & Format$(largest(6) * 1000#, "0.000")
        Debug.Print "Cylinder is only a candidate. Its sign is NOT a force direction; its axis point is NOT necessarily the axial centre."
    Else
        Debug.Print label & " has no analytic cylindrical face; inspect imported surfaces and a reference axis manually."
    End If
End Sub

Private Function UniqueAssemblyPath() As String
    Dim folder As String, stem As String, candidate As String, suffix As Long
    folder = PROJECT_ROOT & OUTPUT_FOLDER
    If Len(Dir$(folder, vbDirectory)) = 0 Then Err.Raise vbObjectError + 50, , "Output folder missing: " & folder
    stem = folder & "ARGUS_Layout_" & IIf(FOUR_THRUSTER_VARIANT, "4", "6") & "thr_" & Format$(Now, "yyyymmdd_hhnnss")
    candidate = stem & ".SLDASM"
    Do While Len(Dir$(candidate)) > 0
        suffix = suffix + 1
        candidate = stem & "_" & CStr(suffix) & ".SLDASM"
    Loop
    UniqueAssemblyPath = candidate
End Function

Private Function DisplayPoint(ByVal x As Double, ByVal y As Double, ByVal z As Double) As Variant
    DisplayPoint = V(Mm(x), -Mm(y), Mm(z))
End Function
Private Function Mm(ByVal value As Double) As Double
    Mm = value * 0.001
End Function
Private Function Radians(ByVal degrees As Double) As Double
    Radians = degrees * (4# * Atn(1#)) / 180#
End Function
Private Function V(ByVal x As Double, ByVal y As Double, ByVal z As Double) As Variant
    Dim result(0 To 2) As Double
    result(0) = x: result(1) = y: result(2) = z
    V = result
End Function
Private Function Add(ByVal a As Variant, ByVal b As Variant) As Variant
    Add = V(a(0) + b(0), a(1) + b(1), a(2) + b(2))
End Function
Private Function Subtract(ByVal a As Variant, ByVal b As Variant) As Variant
    Subtract = V(a(0) - b(0), a(1) - b(1), a(2) - b(2))
End Function
Private Function Scale(ByVal a As Variant, ByVal k As Double) As Variant
    Scale = V(a(0) * k, a(1) * k, a(2) * k)
End Function
Private Function Dot(ByVal a As Variant, ByVal b As Variant) As Double
    Dot = a(0) * b(0) + a(1) * b(1) + a(2) * b(2)
End Function
Private Function Cross(ByVal a As Variant, ByVal b As Variant) As Variant
    Cross = V(a(1) * b(2) - a(2) * b(1), a(2) * b(0) - a(0) * b(2), a(0) * b(1) - a(1) * b(0))
End Function
Private Function Norm(ByVal a As Variant) As Double
    Norm = Sqr(Dot(a, a))
End Function
Private Function Unit(ByVal a As Variant) As Variant
    Dim magnitude As Double
    magnitude = Norm(a)
    If magnitude < 0.000000000001 Then Err.Raise vbObjectError + 60, , "Zero axis or parallel secondary reference vectors."
    Unit = Scale(a, 1# / magnitude)
End Function
Private Function Perpendicular(ByVal reference As Variant, ByVal axis As Variant) As Variant
    Perpendicular = Unit(Subtract(reference, Scale(axis, Dot(reference, axis))))
End Function
Private Function Triple(ByVal a As Variant) As String
    Triple = "(" & Format$(a(0), "0.000000") & ", " & Format$(a(1), "0.000000") & ", " & Format$(a(2), "0.000000") & ")"
End Function

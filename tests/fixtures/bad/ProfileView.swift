import SwiftUI

final class ProfileModel: ObservableObject {
    @Published var name = "Ada"
}

struct ProfileView: View {
    @StateObject var model = ProfileModel()
    @State private var pulse = false
    var body: some View {
        NavigationView {
            VStack {
                Text(model.name).font(.system(size: 28))
                    .foregroundColor(Color(red: 0.2, green: 0.3, blue: 0.9))
                Button(action: { pulse.toggle() }) {
                    Image(systemName: "gearshape")
                        .frame(width: 24, height: 24)
                }
                Text("Edit").onTapGesture { pulse.toggle() }
                Circle().frame(width: 80, height: 80)
                    .scaleEffect(pulse ? 1.2 : 1)
                    .animation(.easeInOut.repeatForever(), value: pulse)
                    .glassEffect()
            }
        }
    }
}

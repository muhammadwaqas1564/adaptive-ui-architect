import SwiftUI

@Observable final class ProfileModel {
    var name = "Ada"
}

struct ProfileView: View {
    @State private var model = ProfileModel()
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    var body: some View {
        NavigationStack {
            VStack(spacing: 16) {
                Text(model.name).font(.title).foregroundStyle(Theme.text)
                Button { } label: {
                    Image(systemName: "gearshape")
                        .frame(minWidth: 44, minHeight: 44)
                }
                .accessibilityLabel("Settings")
                Button("Edit profile") { }
                if #available(iOS 26, *) {
                    Button("Save") { }.buttonStyle(.glassProminent)
                } else {
                    Button("Save") { }.buttonStyle(.borderedProminent)
                }
            }
            .animation(reduceMotion ? nil : .smooth, value: model.name)
            .navigationTitle("Profile")
        }
    }
}
